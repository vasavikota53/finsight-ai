
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    PageBreak,
)


NAVY = colors.HexColor("#17365D")
LIGHT_BLUE = colors.HexColor("#DCE6F1")
GREY = colors.HexColor("#666666")


def safe_text(value):
    if value is None or value == "":
        return "Not available"
    return escape(str(value))


def make_table(rows, widths=None):
    table = Table(rows, colWidths=widths, repeatRows=1)

    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), NAVY),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("GRID", (0, 0), (-1, -1), 0.4, colors.grey),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1),
         [colors.white, LIGHT_BLUE]),
        ("PADDING", (0, 0), (-1, -1), 6),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
    ]))

    return table


def add_paragraph(story, text, style):
    story.append(Paragraph(text, style))
    story.append(Spacer(1, 5))


def display_value(value, unit=None):
    if value is None:
        return "Not available"

    result = str(value)

    if unit == "USD_million":
        result = f"${value:,.2f} million"
    elif unit == "percent":
        result = f"{value:.2f}%"

    return safe_text(result)


def generate_pdf(data, output_path):

    document = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        rightMargin=40,
        leftMargin=40,
        topMargin=40,
        bottomMargin=40
    )

    styles = getSampleStyleSheet()

    title_style = ParagraphStyle(
        "ReportTitle",
        parent=styles["Title"],
        fontSize=22,
        textColor=NAVY,
        spaceAfter=12
    )

    heading_style = ParagraphStyle(
        "SectionHeading",
        parent=styles["Heading2"],
        fontSize=14,
        textColor=NAVY,
        spaceBefore=15,
        spaceAfter=8
    )

    subheading_style = ParagraphStyle(
        "SubHeading",
        parent=styles["Heading3"],
        textColor=NAVY,
        spaceBefore=9,
        spaceAfter=5
    )

    body_style = styles["BodyText"]

    small_style = ParagraphStyle(
        "SmallText",
        parent=body_style,
        fontSize=8,
        leading=11,
        textColor=GREY
    )

    story = []

    # --------------------------------------------------
    # TITLE AND DOCUMENT DETAILS
    # --------------------------------------------------

    story.append(Paragraph("FINSIGHT AI", title_style))
    story.append(
        Paragraph("Financial Research Analysis Report",
                  styles["Heading2"])
    )
    story.append(Spacer(1, 15))

    details = [
        ["Company", safe_text(data.get("company_name"))],
        ["Analysis Date", safe_text(data.get("analyzed_at"))],
        ["Source Document", safe_text(data.get("scan_source"))],
    ]

    story.append(make_table(
        [["Report Detail", "Information"]] + details,
        [2 * inch, 4.5 * inch]
    ))

    # --------------------------------------------------
    # 1. EXECUTIVE SUMMARY
    # --------------------------------------------------

    story.append(Paragraph("1. Executive Summary", heading_style))

    summary = data.get("executive_summary")

    add_paragraph(
        story,
        safe_text(summary),
        body_style
    )

    # --------------------------------------------------
    # 2. EXTRACTED FINANCIAL METRICS
    # --------------------------------------------------

    story.append(
        Paragraph("2. Extracted Financial Metrics", heading_style)
    )

    metrics = data.get("extracted_metrics") or {}

    if isinstance(metrics, dict) and metrics:

        metric_rows = [
            ["Financial Metric", "Extracted Value"]
        ]

        for key, value in metrics.items():

            if isinstance(value, (dict, list)):
                value = str(value)

            metric_rows.append([
                safe_text(str(key).replace("_", " ").title()),
                safe_text(value)
            ])

        story.append(make_table(
            metric_rows,
            [2.5 * inch, 4 * inch]
        ))

    else:
        add_paragraph(
            story,
            "No extracted financial metrics were returned.",
            body_style
        )

    # --------------------------------------------------
    # 3. FINANCIAL RATIOS
    # --------------------------------------------------

    story.append(
        Paragraph("3. Financial Ratio Analysis", heading_style)
    )

    ratios = data.get("ratios") or {}

    if isinstance(ratios, dict) and ratios:

        ratio_rows = [["Financial Ratio", "Value"]]

        for key, value in ratios.items():

            ratio_rows.append([
                safe_text(str(key).replace("_", " ").title()),
                safe_text(value)
            ])

        story.append(make_table(
            ratio_rows,
            [3 * inch, 3.5 * inch]
        ))

    else:
        add_paragraph(
            story,
            "Financial ratios were not available.",
            body_style
        )

    # --------------------------------------------------
    # 4. RED FLAG ANALYSIS
    # --------------------------------------------------

    story.append(
        Paragraph("4. Red Flag Analysis", heading_style)
    )

    add_paragraph(
        story,
        f"<b>Overall Risk Score:</b> "
        f"{safe_text(data.get('risk_score'))} / 100",
        body_style
    )

    add_paragraph(
        story,
        f"<b>Risk Level:</b> {safe_text(data.get('risk_level'))}",
        body_style
    )

    add_paragraph(
        story,
        f"<b>Total Red Flags:</b> "
        f"{safe_text(data.get('total_flags'))}",
        body_style
    )

    flags = data.get("flags") or []

    if flags:

        for index, flag in enumerate(flags, start=1):

            story.append(Paragraph(
                f"{index}. {safe_text(flag.get('title'))}",
                subheading_style
            ))

            add_paragraph(
                story,
                f"<b>Severity:</b> "
                f"{safe_text(flag.get('severity'))}",
                body_style
            )

            add_paragraph(
                story,
                f"<b>Description:</b> "
                f"{safe_text(flag.get('description'))}",
                body_style
            )

            if flag.get("evidence"):
                add_paragraph(
                    story,
                    f"<b>Evidence:</b> "
                    f"{safe_text(flag.get('evidence'))}",
                    body_style
                )

            if flag.get("implications"):
                add_paragraph(
                    story,
                    f"<b>Implications:</b> "
                    f"{safe_text(flag.get('implications'))}",
                    body_style
                )

            recommendations = flag.get("recommendations") or []

            if recommendations:
                story.append(Paragraph(
                    "<b>Recommendations:</b>",
                    body_style
                ))

                for recommendation in recommendations:
                    add_paragraph(
                        story,
                        f"- {safe_text(recommendation)}",
                        body_style
                    )

    else:
        add_paragraph(
            story,
            "No red flags were returned by the analysis agent.",
            body_style
        )

    # --------------------------------------------------
    # 5. COMPANY COMPARISON
    # --------------------------------------------------

    story.append(
        Paragraph("5. Company Comparison", heading_style)
    )

    comparison = data.get("comparison") or {}

    if comparison.get("status") == "success":

        company_a = comparison.get("company_a", "Company A")
        company_b = comparison.get("company_b", "Company B")

        story.append(Paragraph(
            f"<b>Companies:</b> {safe_text(company_a)} vs "
            f"{safe_text(company_b)}",
            body_style
        ))

        years = comparison.get("financial_years") or []

        if years:
            add_paragraph(
                story,
                f"<b>Financial Years:</b> "
                f"{safe_text(', '.join(map(str, years)))}",
                body_style
            )

        # Revenue and other financial comparisons

        story.append(
            Paragraph("5.1 Financial Performance Comparison",
                      subheading_style)
        )

        financial_comparisons = (
            comparison.get("financial_comparisons") or []
        )

        if financial_comparisons:

            rows = [[
                "Metric",
                "Year",
                str(company_a),
                str(company_b),
                "Higher Company"
            ]]

            for item in financial_comparisons:

                evidence = item.get("evidence") or {}

                rows.append([
                    safe_text(item.get("metric")),
                    safe_text(item.get("financial_year")),
                    display_value(
                        item.get("company_a"),
                        item.get("unit")
                    ),
                    display_value(
                        item.get("company_b"),
                        item.get("unit")
                    ),
                    safe_text(item.get("higher_company"))
                    if item.get("higher_company")
                    else "Not comparable"
                ])

            story.append(make_table(
                rows,
                [1.15 * inch, 0.65 * inch,
                 1.45 * inch, 1.45 * inch, 1.3 * inch]
            ))

        else:
            add_paragraph(
                story,
                "No financial comparison records were returned.",
                body_style
            )

        # Ratio comparisons

        story.append(
            Paragraph("5.2 Financial Ratio Comparison",
                      subheading_style)
        )

        ratio_comparisons = (
            comparison.get("ratio_comparisons") or []
        )

        if ratio_comparisons:

            rows = [[
                "Ratio",
                "Year",
                str(company_a),
                str(company_b),
                "Higher Company"
            ]]

            for item in ratio_comparisons:

                rows.append([
                    safe_text(item.get("metric")),
                    safe_text(item.get("financial_year")),
                    display_value(
                        item.get("company_a"),
                        item.get("unit")
                    ),
                    display_value(
                        item.get("company_b"),
                        item.get("unit")
                    ),
                    safe_text(item.get("higher_company"))
                    if item.get("higher_company")
                    else "Not comparable"
                ])

            story.append(make_table(
                rows,
                [1.3 * inch, 0.65 * inch,
                 1.4 * inch, 1.4 * inch, 1.25 * inch]
            ))

        else:
            add_paragraph(
                story,
                "No ratio comparison records were returned.",
                body_style
            )

        # Evidence

        story.append(
            Paragraph("5.3 Supporting Evidence",
                      subheading_style)
        )

        evidence_count = 0

        for category in [
            ("Financial Metrics", financial_comparisons),
            ("Financial Ratios", ratio_comparisons)
        ]:

            category_name, records = category

            if not records:
                continue

            story.append(
                Paragraph(category_name, styles["Heading4"])
            )

            for item in records:

                evidence = item.get("evidence") or {}

                for company_key, company_name in [
                    ("company_a", company_a),
                    ("company_b", company_b)
                ]:

                    entry = evidence.get(company_key)

                    if not entry:
                        continue

                    source = (
                        entry.get("source_filename")
                        or entry.get("source_file")
                        or "Not available"
                    )

                    supporting_text = (
                        entry.get("evidence")
                        or entry.get("supporting_evidence")
                        or "Not available"
                    )

                    year = (
                        entry.get("financial_year")
                        or entry.get("fiscal_year")
                        or item.get("financial_year")
                    )

                    evidence_text = (
                        f"<b>{safe_text(company_name)} - "
                        f"{safe_text(item.get('metric'))} "
                        f"({safe_text(year)})</b><br/>"
                        f"Source: {safe_text(source)}<br/>"
                        f"Chunk ID: {safe_text(entry.get('chunk_id'))}"
                        f"<br/>Supporting Evidence: "
                        f"{safe_text(supporting_text)}"
                    )

                    story.append(Paragraph(
                        evidence_text,
                        small_style
                    ))
                    story.append(Spacer(1, 6))
                    evidence_count += 1

        if evidence_count == 0:
            add_paragraph(
                story,
                "No supporting evidence records were supplied.",
                body_style
            )

        # Insights

        story.append(
            Paragraph("5.4 Comparison Insights",
                      subheading_style)
        )

        insights = comparison.get("insights") or []

        if insights:
            for insight in insights:
                if isinstance(insight, dict):
                    insight = (
                        insight.get("description")
                        or insight.get("insight")
                        or str(insight)
                    )

                add_paragraph(
                    story,
                    f"- {safe_text(insight)}",
                    body_style
                )
        else:
            add_paragraph(
                story,
                "No additional comparison insights were returned.",
                body_style
            )

    else:

        add_paragraph(
            story,
            safe_text(
                comparison.get(
                    "message",
                    "Company comparison is currently unavailable."
                )
            ),
            body_style
        )

    # --------------------------------------------------
    # 6. OUTLOOK AND KEY TAKEAWAYS
    # --------------------------------------------------

    story.append(
        Paragraph("6. Financial Outlook and Key Takeaways",
                  heading_style)
    )

    takeaways = data.get("key_takeaways") or []

    if takeaways:

        for takeaway in takeaways:
            add_paragraph(
                story,
                f"- {safe_text(takeaway)}",
                body_style
            )

    else:
        add_paragraph(
            story,
            "No additional takeaways were returned by the analysis agent.",
            body_style
        )

    story.append(Spacer(1, 15))

    # --------------------------------------------------
    # 7. METHODOLOGY AND DISCLAIMER
    # --------------------------------------------------

    story.append(
        Paragraph("7. Methodology and Disclaimer", heading_style)
    )

    add_paragraph(
        story,
        "This report combines extracted financial information, "
        "financial ratio analysis, red-flag detection, and company "
        "comparison results. Financial metrics are presented using "
        "the values and supporting evidence returned by the source "
        "documents and analysis agents. Calculated ratios are "
        "identified through their supporting evidence.",
        body_style
    )

    add_paragraph(
        story,
        "Unavailable values indicate that sufficient source data "
        "was not supplied for the relevant company and financial "
        "year. They have not been estimated or fabricated.",
        body_style
    )

    story.append(Spacer(1, 10))

    story.append(Paragraph(
        "Generated by Finsight AI. This automated report is intended "
        "for research and informational purposes only. It should "
        "not be treated as investment advice and should be reviewed "
        "by a qualified financial professional.",
        styles["Italic"]
    ))

    document.build(story)

    return output_path
