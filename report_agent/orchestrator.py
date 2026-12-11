
from pathlib import Path

from red_flag_agent.agent import RedFlagAgent
from report_agent.pdf_generator import generate_pdf

from comparison_agent.metrics import load_extraction_data
from comparison_agent.comparator import compare_companies


BASE_DIR = Path(__file__).resolve().parents[1]


class FinancialResearchOrchestrator:
    """
    Coordinates the Red Flag and Comparison Agents
    to generate a financial research report.
    """

    def __init__(self):
        self.red_flag_agent = RedFlagAgent()

    def get_company_comparison(self):
        """Load existing extraction data and run the Comparison Agent."""

        amazon_file = (
            BASE_DIR / "extraction_outputs" /
            "amazon_extracted_data.json"
        )

        apple_file = (
            BASE_DIR / "extraction_outputs" /
            "apple_extracted_data.json"
        )

        if not amazon_file.exists() or not apple_file.exists():
            return {
                "status": "unavailable",
                "message": "Amazon or Apple extraction data is missing."
            }

        amazon_data = load_extraction_data(amazon_file)
        apple_data = load_extraction_data(apple_file)

        comparison = compare_companies(amazon_data, apple_data)

        return comparison

    def analyze_document(
       self,
       pdf_path,
       company_name=None,
       source_filename=None
    ):
        pdf_path = Path(pdf_path)

        if not pdf_path.exists():
            raise FileNotFoundError("Uploaded PDF was not found.")

        # Step 1: Run the Red Flag Agent
        red_flag_report = self.red_flag_agent.scan_document(
            file_path=pdf_path,
            company_name=company_name
        )

        # Step 2: Run the Company Comparison Agent
        try:
            comparison_data = self.get_company_comparison()
        except Exception as exc:
            print("Comparison Agent error:", str(exc))

            comparison_data = {
                "status": "unavailable",
                "message": "Company comparison could not be generated."
            }

        # Step 3: Collect outputs from the agents
        report_data = {
            "company_name": red_flag_report.company_name,
            "analyzed_at": red_flag_report.analyzed_at,
            "scan_source": source_filename or pdf_path.name,
            "risk_score": red_flag_report.overall_risk_score,
            "risk_level": red_flag_report.overall_risk_level,
            "executive_summary": red_flag_report.executive_summary,
            "key_takeaways": red_flag_report.key_takeaways,
            "total_flags": red_flag_report.total_flags,

            "flags": [
                flag.model_dump(mode="json")
                for flag in red_flag_report.flags
            ],

            "ratios": (
                red_flag_report.ratios.model_dump()
                if red_flag_report.ratios else {}
            ),

            "extracted_metrics": (
                red_flag_report.extracted_metrics or {}
            ),

            "comparison": comparison_data,
        }

        # Step 4: Generate the final PDF
        output_dir = BASE_DIR / "generated_reports"
        output_dir.mkdir(exist_ok=True)

        pdf_path_output = output_dir / (
            f"{pdf_path.stem}_financial_report.pdf"
        )

        generate_pdf(report_data, pdf_path_output)

        return {
            "report_data": report_data,
            "pdf_path": str(pdf_path_output.resolve())
        }
