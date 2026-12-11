
"""
Financial Metric Extractor.
Extracts numerical financial line items from unstructured text or statements
using domain-specific financial regex patterns, accounting terminology, and unit scalers.
"""

import re
from typing import Dict, Optional

from ..models import FinancialPeriod


class MetricExtractor:
    """Parses text for quantitative financial statement lines."""

    PATTERNS = {
        "revenue": [
            r"(?:total\s+(?:net\s+)?(?:revenues?|sales)|revenue)\s*[:\-\u2014]?\s*[\$€£₹]?\s*([\(\-]?[\d,]+(?:\.\d+)?[\)]?)",
            r"net\s+sales\s*[:\-\u2014]?\s*[\$€£₹]?\s*([\(\-]?[\d,]+(?:\.\d+)?[\)]?)",
        ],
        "cost_of_goods_sold": [
            r"(?:cost\s+of\s+(?:goods\s+sold|sales|revenues?)|cogs)\s*[:\-\u2014]?\s*[\$€£₹]?\s*([\(\-]?[\d,]+(?:\.\d+)?[\)]?)",
        ],
        "gross_profit": [
            r"gross\s+(?:profit|margin)\s*[:\-\u2014]?\s*[\$€£₹]?\s*([\(\-]?[\d,]+(?:\.\d+)?[\)]?)",
        ],
        "operating_expenses": [
            r"total\s+operating\s+expenses\s*[:\-\u2014]?\s*[\$€£₹]?\s*([\(\-]?[\d,]+(?:\.\d+)?[\)]?)",
            r"operating\s+expenses\s*[:\-\u2014]?\s*[\$€£₹]?\s*([\(\-]?[\d,]+(?:\.\d+)?[\)]?)",
        ],
        "operating_income": [
            r"(?:operating\s+income|operating\s+profit|operating\s+loss|ebit)\s*[:\-\u2014]?\s*[\$€£₹]?\s*([\(\-]?[\d,]+(?:\.\d+)?[\)]?)",
            r"income\s+(?:loss\s+)?from\s+operations\s*[:\-\u2014]?\s*[\$€£₹]?\s*([\(\-]?[\d,]+(?:\.\d+)?[\)]?)",
        ],
        "interest_expense": [
            r"(?:interest\s+expense|finance\s+costs?|interest\s+and\s+debt\s+expense)\s*[:\-\u2014]?\s*[\$€£₹]?\s*([\(\-]?[\d,]+(?:\.\d+)?[\)]?)",
        ],
        "net_income": [
            r"(?:net\s+income|net\s+profit|net\s+loss|profit\s+after\s+tax|net\s+earnings)\s*[:\-\u2014]?\s*[\$€£₹]?\s*([\(\-]?[\d,]+(?:\.\d+)?[\)]?)",
        ],
        "operating_cash_flow": [
            r"(?:net\s+cash\s+(?:provided\s+by|from)\s+operating\s+activities|operating\s+cash\s+flow|cash\s+from\s+operations)\s*[:\-\u2014]?\s*[\$€£₹]?\s*([\(\-]?[\d,]+(?:\.\d+)?[\)]?)",
        ],
        "total_assets": [
            r"total\s+assets\s*[:\-\u2014]?\s*[\$€£₹]?\s*([\(\-]?[\d,]+(?:\.\d+)?[\)]?)",
        ],
        "current_assets": [
            r"total\s+current\s+assets\s*[:\-\u2014]?\s*[\$€£₹]?\s*([\(\-]?[\d,]+(?:\.\d+)?[\)]?)",
        ],
        "cash_and_equivalents": [
            r"(?:cash\s+and\s+cash\s+equivalents|cash\s+and\s+marketable\s+securities)\s*[:\-\u2014]?\s*[\$€£₹]?\s*([\(\-]?[\d,]+(?:\.\d+)?[\)]?)",
        ],
        "accounts_receivable": [
            r"(?:accounts\s+receivable(?:,\s*net)?|trade\s+receivables?)\s*[:\-\u2014]?\s*[\$€£₹]?\s*([\(\-]?[\d,]+(?:\.\d+)?[\)]?)",
        ],
        "inventory": [
            r"(?:inventories|total\s+inventor(?:y|ies))\s*[:\-\u2014]?\s*[\$€£₹]?\s*([\(\-]?[\d,]+(?:\.\d+)?[\)]?)",
        ],
        "total_debt": [
            r"(?:total\s+debt|total\s+borrowings)\s*[:\-\u2014]?\s*[\$€£₹]?\s*([\(\-]?[\d,]+(?:\.\d+)?[\)]?)",
        ],
        "short_term_debt": [
            r"(?:short[- ]term\s+debt|current\s+portion\s+of\s+long[- ]term\s+debt|current\s+borrowings)\s*[:\-\u2014]?\s*[\$€£₹]?\s*([\(\-]?[\d,]+(?:\.\d+)?[\)]?)",
        ],
        "long_term_debt": [
            r"(?:long[- ]term\s+debt(?:,\s*less\s+current\s+portion)?|long[- ]term\s+borrowings)\s*[:\-\u2014]?\s*[\$€£₹]?\s*([\(\-]?[\d,]+(?:\.\d+)?[\)]?)",
        ],
        "stockholders_equity": [
            r"total\s+(?:stockholders['’]?|shareholders['’]?|equity)\s+equity\s*[:\-\u2014]?\s*[\$€£₹]?\s*([\(\-]?[\d,]+(?:\.\d+)?[\)]?)",
            r"shareholders['’]?\s+funds\s*[:\-\u2014]?\s*[\$€£₹]?\s*([\(\-]?[\d,]+(?:\.\d+)?[\)]?)",
        ],
        "total_liabilities": [
            r"total\s+liabilities\s*[:\-\u2014]?\s*[\$€£₹]?\s*([\(\-]?[\d,]+(?:\.\d+)?[\)]?)",
        ],
    }

    def _parse_number(self, raw_str: str) -> Optional[float]:
        """Converts strings like '(1,234.5)' or '54,321' into float."""

        clean = raw_str.strip()
        is_negative = False

        if clean.startswith("(") and clean.endswith(")"):
            is_negative = True
            clean = clean[1:-1]
        elif clean.startswith("-"):
            is_negative = True
            clean = clean[1:]

        clean = (
            clean.replace(",", "")
            .replace("$", "")
            .replace("€", "")
            .replace("£", "")
            .replace("₹", "")
            .strip()
        )

        try:
            value = float(clean)
            return -value if is_negative else value
        except ValueError:
            return None

    def _detect_scale(self, text: str) -> float:
        """Determines if numbers are expressed in millions, billions, or thousands."""

        lower = text.lower()

        if "in millions" in lower or "(millions)" in lower or "$ in millions" in lower:
            return 1_000_000.0
        elif "in billions" in lower or "(billions)" in lower or "$ in billions" in lower:
            return 1_000_000_000.0
        elif "in thousands" in lower or "(thousands)" in lower or "$ in thousands" in lower:
            return 1_000.0

        return 1.0

    def _get_statement_years(self, page_text: str) -> list[int]:
        """Find the financial-year columns in a statement."""

        for line in page_text.splitlines():
            years = re.findall(r"\b20\d{2}\b", line)

            if len(years) >= 2:
                return [int(year) for year in years]

        return []

    def _get_row_value(
        self,
        page_text: str,
        labels: list[str],
        year_index: int,
    ) -> Optional[float]:
        """
        Extract a financial statement row value.

        Supports values on the same line or on the immediately
        following line when PDF text extraction wraps a row.
        """

        number_pattern = (
            r"\(\s*\d[\d,]*(?:\.\d+)?\s*\)"
            r"|-?\d[\d,]*(?:\.\d+)?"
            r"|[\u2014\u2013]"
        )

        lines = page_text.splitlines()

        for index, line in enumerate(lines):
            for label in labels:
                match = re.search(label, line, re.IGNORECASE)

                if not match:
                    continue

                remaining_text = line[match.end():]
                numbers = re.findall(number_pattern, remaining_text)

                # Check the next line if the values wrapped.
                if not numbers and index + 1 < len(lines):
                    numbers = re.findall(number_pattern, lines[index + 1])

                if year_index < 0 or year_index >= len(numbers):
                    continue

                raw_value = numbers[year_index].strip()

                if raw_value in ("\u2014", "\u2013"):
                    return 0.0

                return self._parse_number(raw_value)

        return None

    def extract_period_from_pages(
        self,
        pages: list[str],
        target_year: Optional[int] = None,
    ) -> FinancialPeriod:
        """
        Extract financial metrics from actual statement pages,
        selecting the requested year column.
        """

        statement_pages = {
            "operations": None,
            "cash_flow": None,
            "balance_sheet": None,
        }

        for page in pages:
            normalized_page = " ".join(page.casefold().split())

            if "consolidated statements of operations" in normalized_page:
                statement_pages["operations"] = page

            elif "consolidated statements of cash flows" in normalized_page:
                statement_pages["cash_flow"] = page

            elif "consolidated balance sheets" in normalized_page:
                statement_pages["balance_sheet"] = page

        # Find the available financial years.
        available_years = []

        for page in statement_pages.values():
            if page:
                available_years.extend(self._get_statement_years(page))

        if not available_years:
            return FinancialPeriod(period_name="Unknown")

        year = target_year if target_year is not None else max(available_years)
        values: Dict[str, float] = {}

        def extract(
            statement_name: str,
            metric_name: str,
            labels: list[str],
        ) -> None:
            page = statement_pages.get(statement_name)

            if not page:
                return

            years = self._get_statement_years(page)

            if year not in years:
                return

            year_index = years.index(year)

            value = self._get_row_value(
                page,
                labels,
                year_index,
            )

            if value is not None:
                values[metric_name] = value

        # Income statement
        extract("operations", "revenue", [
            r"Total net sales",
        ])

        extract("operations", "cost_of_goods_sold", [
            r"Cost of sales",
        ])

        extract("operations", "operating_expenses", [
            r"Total operating expenses",
        ])

        extract("operations", "operating_income", [
            r"Operating income",
        ])

        extract("operations", "interest_expense", [
            r"Interest expense",
        ])

        extract("operations", "net_income", [
            r"Net income",
        ])

        # Interest expense is stored as a positive magnitude
        # for interest coverage calculations.
        if "interest_expense" in values:
            values["interest_expense"] = abs(values["interest_expense"])

        # Cash flow statement
        extract("cash_flow", "operating_cash_flow", [
            r"Net cash provided by \(used in\) operating activities",
        ])

        extract("cash_flow", "capital_expenditures", [
            r"Purchases of property and equipment",
        ])

        extract("cash_flow", "depreciation_amortization", [
            r"Depreciation and amortization of property and equipment.*",
        ])

        if "capital_expenditures" in values:
            values["capital_expenditures"] = abs(values["capital_expenditures"])

        # Balance sheet
        extract("balance_sheet", "cash_and_equivalents", [
            r"Cash and cash equivalents",
        ])

        extract("balance_sheet", "inventory", [
            r"Inventories",
        ])

        extract("balance_sheet", "accounts_receivable", [
            r"Accounts receivable, net and other",
            r"Accounts receivable, net",
        ])

        extract("balance_sheet", "current_assets", [
            r"Total current assets",
        ])

        extract("balance_sheet", "total_assets", [
            r"Total assets",
        ])

        extract("balance_sheet", "current_liabilities", [
            r"Total current liabilities",
        ])

        extract("balance_sheet", "long_term_debt", [
            r"Long-term debt",
        ])

        extract("balance_sheet", "stockholders_equity", [
            r"Total stockholders[’']\s+equity",
        ])

        # Derive total liabilities only when both source values exist.
        # Accounting equation: Assets = Liabilities + Equity.
        if (
            "total_liabilities" not in values
            and "total_assets" in values
            and "stockholders_equity" in values
        ):
            values["total_liabilities"] = (
                values["total_assets"] - values["stockholders_equity"]
            )

        # Derive gross profit only when source values exist.
        if (
            "revenue" in values
            and "cost_of_goods_sold" in values
        ):
            values["gross_profit"] = (
                values["revenue"] - values["cost_of_goods_sold"]
            )

        return FinancialPeriod(
            period_name=f"FY{year}",
            **values,
        )

    def extract_period(
        self,
        text: str,
        period_name: str = "Extracted",
    ) -> FinancialPeriod:
        """Extracts financial metrics from a block of text or statement table."""

        values: Dict[str, float] = {}

        for metric_name, regex_list in self.PATTERNS.items():
            for pattern in regex_list:
                match = re.search(pattern, text, re.IGNORECASE)

                if match:
                    parsed = self._parse_number(match.group(1))

                    if parsed is not None:
                        matched_full = match.group(0).lower()

                        if "loss" in matched_full and parsed > 0:
                            parsed = -parsed

                        values[metric_name] = parsed
                        break

        # Derive gross profit when revenue and cost of goods sold exist.
        if (
            "gross_profit" not in values
            and "revenue" in values
            and "cost_of_goods_sold" in values
        ):
            values["gross_profit"] = (
                values["revenue"] - values["cost_of_goods_sold"]
            )

        # Derive total debt when both short-term and long-term debt exist.
        if "total_debt" not in values:
            short_debt = values.get("short_term_debt", 0.0)
            long_debt = values.get("long_term_debt", 0.0)

            if short_debt > 0 or long_debt > 0:
                values["total_debt"] = short_debt + long_debt

        return FinancialPeriod(
            period_name=period_name,
            **values,
        )
