from comparison_agent.metrics import (
    normalize_extraction_data,
    load_extraction_data
)


METRIC_ALIASES = {
    "revenue": "revenue",
    "net sales": "revenue",
    "sales revenue": "revenue",
    "net income": "net income",
    "net profit": "net income",
    "operating income": "operating income",
    "operating profit": "operating income",
    "total assets": "total assets",
    "total liabilities": "total liabilities",
    "shareholders equity": "shareholders equity",
    "stockholders equity": "shareholders equity",
    "operating cash flow": "operating cash flow",
    "investing cash flow": "investing cash flow",
    "financing cash flow": "financing cash flow"
}


def canonical_name(name):
    """Convert equivalent metric names into a common name."""
    if not name:
        return ""

    cleaned = " ".join(
        name.lower().replace("'", "").replace("-", " ").split()
    )

    return METRIC_ALIASES.get(cleaned, cleaned)


def get_financial_year(item):
    """Support both financial_year and fiscal_year fields."""
    return item.get("financial_year") or item.get("fiscal_year")


def find_entry(entries, metric_name, year):
    """Find a metric using aliases and financial year."""

    target = canonical_name(metric_name)

    for item in entries:
        name = item.get("metric") or item.get("ratio")

        if (
            name
            and canonical_name(name) == target
            and str(get_financial_year(item)) == str(year)
        ):
            return item

    return None


def compare_values(
    value_a,
    value_b,
    unit,
    company_a="Company A",
    company_b="Company B"
):
    """Calculate absolute and percentage differences."""

    if value_a is None or value_b is None:
        return {
            "difference": None,
            "percentage_difference": None,
            "higher_company": None,
            "status": "unavailable",
            "unit": unit
        }

    difference = value_b - value_a

    percentage_difference = (
        (difference / abs(value_a)) * 100
        if value_a != 0
        else None
    )

    if value_a > value_b:
        higher_company = company_a
    elif value_b > value_a:
        higher_company = company_b
    else:
        higher_company = "Equal"

    return {
        "difference": difference,
        "percentage_difference": percentage_difference,
        "higher_company": higher_company,
        "status": "available",
        "unit": unit
    }


def compare_metric(
    company_a,
    company_b,
    metric_name,
    year,
    category="financial_metrics"
):
    """Compare one metric for two companies in the same year."""

    entry_a = find_entry(company_a.get(category, []), metric_name, year)
    entry_b = find_entry(company_b.get(category, []), metric_name, year)

    value_a = (
        entry_a.get("normalized_value")
        if entry_a and entry_a.get("available")
        else None
    )

    value_b = (
        entry_b.get("normalized_value")
        if entry_b and entry_b.get("available")
        else None
    )

    unit_a = entry_a.get("value_unit") if entry_a else None
    unit_b = entry_b.get("value_unit") if entry_b else None

    company_name_a = company_a["company"]
    company_name_b = company_b["company"]

    evidence = {
        "company_a": entry_a,
        "company_b": entry_b
    }

    base = {
        "metric": metric_name,
        "financial_year": str(year),
        "company_a": value_a,
        "company_b": value_b,
        "evidence": evidence
    }

    if value_a is None or value_b is None:
        return {
            **base,
            "unit": unit_a if value_a is not None else unit_b,
            "difference": None,
            "percentage_difference": None,
            "higher_company": None,
            "status": "unavailable"
        }

    if unit_a != unit_b:
        return {
            **base,
            "unit": None,
            "difference": None,
            "percentage_difference": None,
            "higher_company": None,
            "status": "incompatible_units"
        }

    result = compare_values(
        value_a,
        value_b,
        unit_a,
        company_name_a,
        company_name_b
    )

    return {**base, **result}


def calculate_yoy_growth(entries, metric_name):
    """Calculate year-over-year growth for a metric."""

    matching = [
        item for item in entries
        if canonical_name(item.get("metric")) == canonical_name(metric_name)
        and item.get("available")
        and get_financial_year(item) is not None
    ]

    matching.sort(key=lambda item: int(get_financial_year(item)))

    results = []

    for previous, current in zip(matching, matching[1:]):
        previous_year = int(get_financial_year(previous))
        current_year = int(get_financial_year(current))

        if current_year != previous_year + 1:
            continue

        previous_value = previous["normalized_value"]
        current_value = current["normalized_value"]

        growth = (
            ((current_value - previous_value) / abs(previous_value)) * 100
            if previous_value != 0
            else None
        )

        results.append({
            "metric": metric_name,
            "from_year": str(previous_year),
            "to_year": str(current_year),
            "growth_percentage": growth,
            "status": "available" if growth is not None else "undefined"
        })

    return results


def get_available_years(company_a, company_b):
    """Get all financial years available in either company dataset."""

    years = set()

    for company in (company_a, company_b):
        for category in ("financial_metrics", "financial_ratios"):
            for item in company.get(category, []):
                year = get_financial_year(item)

                if year is not None:
                    years.add(str(year))

    return sorted(years, key=int)


def build_chart_data(
    company_a,
    company_b,
    metrics,
    years,
    category="financial_metrics"
):
    """Build chart-ready values without inventing missing data."""

    charts = []

    for metric in metrics:
        values_a = []
        values_b = []
        units = set()

        for year in years:
            entry_a = find_entry(company_a.get(category, []), metric, year)
            entry_b = find_entry(company_b.get(category, []), metric, year)

            value_a = (
                entry_a.get("normalized_value")
                if entry_a and entry_a.get("available")
                else None
            )

            value_b = (
                entry_b.get("normalized_value")
                if entry_b and entry_b.get("available")
                else None
            )

            unit_a = entry_a.get("value_unit") if value_a is not None else None
            unit_b = entry_b.get("value_unit") if value_b is not None else None

            if unit_a:
                units.add(unit_a)

            if unit_b:
                units.add(unit_b)

            if unit_a and unit_b and unit_a != unit_b:
                value_a = None
                value_b = None

            values_a.append(value_a)
            values_b.append(value_b)

        charts.append({
            "metric": metric,
            "years": years,
            "unit": next(iter(units)) if len(units) == 1 else None,
            "company_a": {
                "name": company_a["company"],
                "values": values_a
            },
            "company_b": {
                "name": company_b["company"],
                "values": values_b
            }
        })

    return charts


def generate_insights(comparisons, company_a_name, company_b_name):
    """Generate clear, factual insights using both companies' values."""

    insights = []

    for item in comparisons:
        if item["status"] != "available":
            continue

        value_a = item["company_a"]
        value_b = item["company_b"]
        difference = item["difference"]
        percentage = item["percentage_difference"]

        if value_a is None or value_b is None:
            continue

        metric = item["metric"]
        year = item["financial_year"]
        higher = item["higher_company"]
        unit = item.get("unit")

        if unit == "USD_million":
            formatted_a = f"${value_a:,.2f} million"
            formatted_b = f"${value_b:,.2f} million"
            formatted_difference = f"${abs(difference):,.2f} million"
        else:
            suffix = "%" if unit == "percent" else ""
            formatted_a = f"{value_a:,.2f}{suffix}"
            formatted_b = f"{value_b:,.2f}{suffix}"
            if unit == "percent":
                formatted_difference = (
                    f"{abs(difference):,.2f} percentage points"
                )
            else:
                formatted_difference = f"{abs(difference):,.2f}{suffix}"

        if higher == "Equal":
            message = (
                f"In {year}, {company_a_name} and {company_b_name} "
                f"reported equal {metric} values of {formatted_a}."
            )
        elif percentage is not None:
            lower = (
                company_b_name if higher == company_a_name
                else company_a_name
            )
            higher_value = (
                formatted_a if higher == company_a_name
                else formatted_b
            )
            lower_value = (
                formatted_b if higher == company_a_name
                else formatted_a
            )

            message = (
                f"In {year}, {higher} reported {metric} of "
                f"{higher_value}, which was {formatted_difference} "
                f"({abs(percentage):.2f}%) higher than "
                f"{lower}'s {lower_value}."
            )
        else:
            message = (
                f"In {year}, {higher} reported the higher "
                f"{metric} value."
            )

        insights.append({
            "metric": metric,
            "financial_year": year,
            "message": message
        })

    return insights


def compare_companies(data_a, data_b, year=None, metrics=None):
    """
    Compare two companies across one or multiple financial years.

    If year is supplied, compare only that year.
    If year is None, compare every shared or available year.
    """

    company_a = normalize_extraction_data(data_a)
    company_b = normalize_extraction_data(data_b)

    if metrics is None:
        metrics = [
            "Revenue",
            "Net income",
            "Operating income",
            "Total assets",
            "Total liabilities",
            "Shareholders' equity",
            "Operating cash flow",
            "Investing cash flow",
            "Financing cash flow"
        ]

    available_years = get_available_years(company_a, company_b)

    selected_years = (
        [str(year)]
        if year is not None
        else available_years
    )

    financial_results = []
    ratio_results = []

    ratio_names = sorted({
        item.get("ratio")
        for item in (
            company_a["financial_ratios"]
            + company_b["financial_ratios"]
        )
        if item.get("ratio")
    })

    for selected_year in selected_years:
        for metric in metrics:
            financial_results.append(
                compare_metric(
                    company_a,
                    company_b,
                    metric,
                    selected_year,
                    "financial_metrics"
                )
            )

        for ratio in ratio_names:
            ratio_results.append(
                compare_metric(
                    company_a,
                    company_b,
                    ratio,
                    selected_year,
                    "financial_ratios"
                )
            )

    chart_data = build_chart_data(
        company_a,
        company_b,
        metrics,
        selected_years
    )

    ratio_chart_data = build_chart_data(
        company_a,
        company_b,
        ratio_names,
        selected_years,
        "financial_ratios"
    )

    insights = generate_insights(
        financial_results + ratio_results,
        company_a["company"],
        company_b["company"]
    )

    yearly_trends = {
        company_a["company"]: {
            metric: calculate_yoy_growth(
                company_a["financial_metrics"],
                metric
            )
            for metric in metrics
        },
        company_b["company"]: {
            metric: calculate_yoy_growth(
                company_b["financial_metrics"],
                metric
            )
            for metric in metrics
        }
    }

    return {
        "company_a": company_a["company"],
        "company_b": company_b["company"],
        "financial_years": selected_years,
        "financial_year": str(year) if year is not None else "all",
        "financial_comparisons": financial_results,
        "ratio_comparisons": ratio_results,
        "chart_data": chart_data,
        "ratio_chart_data": ratio_chart_data,
        "yearly_trends": yearly_trends,
        "insights": insights,
        "status": "success"
    }


if __name__ == "__main__":
    data = load_extraction_data(
        "extraction_outputs/amazon_extracted_data.json"
    )

    results = compare_companies(data, data)

    print("Comparison Agent Test")
    print("Company A:", results["company_a"])
    print("Company B:", results["company_b"])
    print("Years:", results["financial_years"])
    print("Financial comparisons:", len(results["financial_comparisons"]))
    print("Chart datasets:", len(results["chart_data"]))
    print("Insights:", len(results["insights"]))
