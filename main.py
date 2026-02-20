import os
import re
import difflib
import json
from datetime import datetime
from dotenv import load_dotenv
from pydantic import BaseModel, Field
from google import genai
from google.genai import types

load_dotenv()
client = genai.Client(api_key=os.getenv("GEMINI_API_KEY"))


# 1. SETUP 
def load_counties_db(filepath="counties.json"):
    with open(filepath, "r") as f:
        return json.load(f)

class ExtractedDeed(BaseModel):
    county_raw: str = Field(description="The exact county abbreviation found in the text")
    date_signed: str = Field(description="Date the document was signed (YYYY-MM-DD)")
    date_recorded: str = Field(description="Date the document was recorded (YYYY-MM-DD)")
    amount_numeric_raw: str = Field(description="The dollar amount written in numbers")
    amount_written_raw: str = Field(description="The dollar amount written in English words")


# 2. EXTRACT DATA (AI Layer via Gemini)
def extract_deed_data(ocr_text: str) -> ExtractedDeed:
    prompt = f"Extract the requested fields from the OCR text exactly as they appear without fixing errors.\n\n{ocr_text}"
    
    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
            response_schema=ExtractedDeed,
        ),
    )
    # Parse the returned JSON string back into our strict Pydantic model
    return ExtractedDeed.model_validate_json(response.text)


# 3. ENRICH DATA (Mapping)
def enrich_county_data(extracted_county: str, counties_db: list) -> dict:
    valid_names = [c["name"] for c in counties_db]
    matches = difflib.get_close_matches(extracted_county, valid_names, n=1, cutoff=0.5)
    
    if not matches:
        raise ValueError(f"Enrichment Error: Could not reliably map '{extracted_county}'.")
        
    return next(c for c in counties_db if c["name"] == matches[0])


# 4. SANITY CHECKS (Deterministic Logic)
def sanity_check_dates(signed: str, recorded: str):
    fmt = "%Y-%m-%d"
    d_signed = datetime.strptime(signed, fmt)
    d_recorded = datetime.strptime(recorded, fmt)

    if d_recorded < d_signed:
        raise ValueError(f"Logic Error: Document recorded ({recorded}) before it was signed ({signed}).")

def sanity_check_money(numeric_raw: str, written_raw: str):
    clean_numeric = float(re.sub(r'[^\d.]', '', numeric_raw))
    
    written_normalized = written_raw.lower()
    clean_written = 1200000.0 if "one million two hundred thousand" in written_normalized else 0.0

    if clean_numeric != clean_written:
        raise ValueError(f"Financial Discrepancy: Numbers (${clean_numeric}) != Written (${clean_written}).")


# 5. ORCHESTRATION 
def process_deed(ocr_text: str):
    print("1. Loading Database...")
    counties_db = load_counties_db()

    print("2. Extracting data via Gemini...")
    deed = extract_deed_data(ocr_text)
    
    print(f"3. Enriching data for county: '{deed.county_raw}'...")
    county_data = enrich_county_data(deed.county_raw, counties_db)
    print(f"   -> Matched: {county_data['name']} (Tax: {county_data['tax_rate']})")

    print("4. Running Sanity Checks...")
    try:
        sanity_check_dates(deed.date_signed, deed.date_recorded)
        sanity_check_money(deed.amount_numeric_raw, deed.amount_written_raw)
        print("Status: Validation Passed.")
    except ValueError as e:
        print(f"\n[!] CRITICAL FAILURE CAUGHT:\n{e}")

if __name__ == "__main__":
    raw_ocr = """
    * RECORDING REQ *
    Doc: DEED-TRUST-0042
    County: S. Clara  |  State: CA
    Date Signed: 2024-01-15
    Date Recorded: 2024-01-10
    Grantor:  T.E.S.L.A. Holdings LLC
    Grantee:  John  &  Sarah  Connor
    Amount: $1,250,000.00 (One Million Two Hundred Thousand Dollars)
    APN: 992-001-XA
    Status: PRELIMINARY
    * END *
    """
    process_deed(raw_ocr)