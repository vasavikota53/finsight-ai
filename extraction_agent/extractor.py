
import os
import json
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types


# --------------------------------------------------
# CONFIGURATION
# --------------------------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")

API_KEY = os.getenv("GEMINI_API_KEY")

MODEL_NAME = "gemini-3.5-flash"


if not API_KEY:
    raise ValueError("Gemini API key not found in .env file")


# --------------------------------------------------
# INITIALIZE GEMINI
# --------------------------------------------------

client = genai.Client(api_key=API_KEY)


# --------------------------------------------------
# FINANCIAL INFORMATION EXTRACTION
# --------------------------------------------------

def extract_financial_information(search_results, company):

    if not search_results:
        return {
            "company": company,
            "financial_metrics": [],
            "financial_ratios": [],
            "performance_numbers": [],
            "status": "No relevant information found"
        }

    # Prepare document context
    context = ""

    for result in search_results:

        context += f"""
Source: {result['source']}
Chunk ID: {result['chunk_id']}

Content:
{result['text']}

------------------------------
"""

    # Instructions for Gemini

    # Optimized instructions for Gemini
    prompt = f"""
You are the Financial Extraction Agent of Finsight AI.

OBJECTIVE:
Extract accurate, verifiable financial information from the
provided annual report content for {company}.

COMPANY:
{company}

EXTRACTION REQUIREMENTS:

1. FINANCIAL METRICS:
Extract:
- Revenue (including Net Sales)
- Net income
- Operating income
- Total assets
- Total liabilities
- Shareholders' equity
- Operating cash flow
- Investing cash flow
- Financing cash flow

2. FINANCIAL RATIOS:
Extract:
- Current ratio
- Debt-to-equity ratio
- Net profit margin
- Return on assets (ROA)
- Return on equity (ROE)

3. PERFORMANCE NUMBERS:
Extract:
- Revenue growth
- Profit growth
- Year-over-year changes

STRICT ACCURACY RULES:

- Use only information present in the supplied document content.
- Never invent, estimate, or assume financial values.
- Associate every value with its correct financial year.
- Never mix values belonging to different financial years.
- Preserve the original currency and units.
- Do not confuse thousands, millions, and billions.
- Preserve negative values and parentheses correctly.
- Distinguish reported values from calculated values.
- Calculate ratios only when all required inputs are available.
- Do not calculate a value if the required inputs are missing.
- Use null for unavailable values.
- Do not treat missing information as zero.

EVIDENCE RULES:

- Include supporting evidence for every extracted value.
- Include the source filename and chunk ID.
- Evidence must directly support the extracted value.
- Do not create source references that are not provided.
- If conflicting values appear, do not silently choose one.

OUTPUT RULES:

- Return valid JSON only.
- Follow the requested structure exactly.
- Do not include Markdown or explanations outside JSON.
- Use "success" only when extraction completes successfully.

JSON STRUCTURE:

{{
    "company": "{company}",
    "financial_metrics": [],
    "financial_ratios": [],
    "performance_numbers": [],
    "status": "success"
}}

DOCUMENT CONTENT:

{context}
"""


    # Send request to Gemini
    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt,
        config=types.GenerateContentConfig(
            temperature=0.1,
            response_mime_type="application/json"
        )
    )

    # Convert JSON response into Python dictionary
    extracted_data = json.loads(response.text)

    return extracted_data
