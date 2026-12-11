import json
import re
from pathlib import Path


MISSING_VALUES = {
    "", "n/a", "na", "not available", "none",
    "null", "missing", "-", "â€”", "â€“"
}

CURRENCY_SYMBOLS = {
    "$": "USD",
    "â‚¬": "EUR",
    "Â£": "GBP",
    "â‚¹": "INR"
}


def parse_financial_value(value, category="metric"):
    """
    Parse a financial value into a normalized representation.

    Monetary values are stored in millions of their original currency.
    Percentages and ratios remain separate.
    Missing or invalid values return None.
    """

    if value is None:
        return {
            "value": None,
            "unit": "unknown",
            "currency": None,
            "available": False
        }

    raw = str(value).strip()

    if raw.lower() in MISSING_VALUES:
        return {
            "value": None,
            "unit": "unknown",
            "currency": None,
            "available": False
        }

    text = raw.replace(",", "").strip()

    negative = "(" in text and ")" in text

    if negative:
        text = text.replace("(", "").replace(")", "").strip()

    is_percentage = "%" in text

    currency = None

    for symbol, code in CURRENCY_SYMBOLS.items():
        if symbol in text:
            currency = code
            break

    currency_match = re.search(
        r"\b(USD|EUR|GBP|INR)\b",
        text,
        re.IGNORECASE
    )

    if currency_match:
        currency = currency_match.group(1).upper()

    multiplier = 1

    if re.search(r"\bbillion\b|\bbn\b", text, re.IGNORECASE):
        multiplier = 1000
    elif re.search(r"\bmillion\b|\bmn\b", text, re.IGNORECASE):
        multiplier = 1
    elif re.search(r"\bthousand\b", text, re.IGNORECASE):
        multiplier = 0.001

    cleaned = re.sub(
        r"[$â‚¬Â£â‚¹,%]|\b(?:USD|EUR|GBP|INR)\b|"
        r"\b(?:billion|million|thousand|bn|mn)\b",
        "",
        text,
        flags=re.IGNORECASE
    ).strip()

    try:
        number = float(cleaned)
    except (ValueError, TypeError):
        return {
            "value": None,
            "unit": "unknown",
            "currency": None,
            "available": False
        }

    if negative:
        number = -abs(number)

    if is_percentage:
        return {
            "value": number,
            "unit": "percent",
            "currency": None,
            "available": True
        }

    if category == "ratio":
        return {
            "value": number,
            "unit": "ratio",
            "currency": None,
            "available": True
        }

    if currency:
        return {
            "value": number * multiplier,
            "unit": f"{currency}_million",
            "currency": currency,
            "available": True
        }

    if multiplier != 1:
        return {
            "value": number * multiplier,
            "unit": "currency_million",
            "currency": None,
            "available": True
        }

    return {
        "value": number,
        "unit": "number",
        "currency": None,
        "available": True
    }


def load_extraction_data(file_path):
    """Load a company's extracted financial JSON."""

    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(
            f"Extraction file not found: {path}"
        )

    with open(path, "r", encoding="utf-8-sig") as file:
        data = json.load(file)

    if data.get("status") != "success":
        raise ValueError("Extraction data is not successful.")

    return data


def normalize_entries(entries, category="metric"):
    """Normalize financial entries while preserving source evidence."""

    normalized = []

    for entry in entries:
        item = entry.copy()

        parsed = parse_financial_value(
            item.get("value"),
            category=category
        )

        item["normalized_value"] = parsed["value"]
        item["value_unit"] = parsed["unit"]
        item["currency"] = parsed["currency"]
        item["available"] = parsed["available"]

        normalized.append(item)

    return normalized


def normalize_extraction_data(data):
    """Normalize all financial categories in an extraction result."""

    return {
        "company": data.get("company", "Unknown"),
        "financial_metrics": normalize_entries(
            data.get("financial_metrics", []),
            category="metric"
        ),
        "financial_ratios": normalize_entries(
            data.get("financial_ratios", []),
            category="ratio"
        ),
        "performance_numbers": normalize_entries(
            data.get("performance_numbers", []),
            category="performance"
        ),
        "status": data.get("status")
    }


if __name__ == "__main__":
    file_path = Path("extraction_outputs/amazon_extracted_data.json")

    data = load_extraction_data(file_path)
    result = normalize_extraction_data(data)

    print("Company:", result["company"])

    print("\nNormalized Financial Metrics:")

    for item in result["financial_metrics"]:
        print(
            item.get("metric"),
            item.get("financial_year"),
            item.get("normalized_value"),
            item.get("value_unit"),
            item.get("available")
        )

    print("\nNormalized Financial Ratios:")

    for item in result["financial_ratios"]:
        print(
            item.get("ratio"),
            item.get("financial_year"),
            item.get("normalized_value"),
            item.get("value_unit")
        )

    print("\nNormalization completed successfully!")
