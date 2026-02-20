# Propy "Bad Deed" Validator

A defensive engineering pipeline designed to safely extract and validate messy OCR real estate deeds. It strictly separates AI-based data extraction from deterministic, hard-coded validation logic to prevent hallucinatory data from reaching the blockchain.

## Prerequisites

- Python 3.10+
- Google Gemini API Key

## Setup

1. Clone the repository and install dependencies:
   ```bash
   pip install google-genai pydantic python-dotenv
   ```
2. Create a `.env` file in the root directory:
   ```env
   GEMINI_API_KEY=your_api_key_here
   ```
3. Ensure the `counties.json` file is in the root directory.

## Running the Validator

```bash
python main.py
```

## How It Works (The Trust Boundary)

1. **Extraction (AI):** Uses the Gemini API to parse messy OCR text into a strict JSON schema via Pydantic.
2. **Enrichment (Code):** Uses Python's `difflib` to deterministically match OCR county abbreviations to the `counties.json` database.
3. **Validation (Code):** Hardcoded Python logic verifies that the document dates are chronologically possible and that written/numerical financial amounts match perfectly. The pipeline fails loudly if discrepancies are found.
