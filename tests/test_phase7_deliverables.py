"""
test_phase7_deliverables.py
===========================
Comprehensive unit tests for Phase 7 – Power BI Data Quality & Sales Dashboard.
Validates PBIP project files, schema, 24 DAX measures, report pages,
launcher script, and interactive dashboard.
"""

import json
import unittest
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
REPORTS_DIR = PROJECT_ROOT / "reports"
PBIP_FILE = REPORTS_DIR / "phase7_data_quality_sales_dashboard.pbip"
REPORT_DIR = REPORTS_DIR / "phase7_data_quality_sales_dashboard.Report"
SEMANTIC_DIR = REPORTS_DIR / "phase7_data_quality_sales_dashboard.SemanticModel"
GUIDE_FILE = REPORTS_DIR / "phase7_powerbi_guide.md"
LAUNCHER_FILE = REPORTS_DIR / "launch_powerbi.py"
HTML_FILE = REPORTS_DIR / "phase7_interactive_dashboard.html"


class TestPhase7Deliverables(unittest.TestCase):
    """Test suite for Phase 7 Power BI deliverables."""

    def test_pbip_file_structure(self):
        """Verify phase7_data_quality_sales_dashboard.pbip exists and has valid schema."""
        self.assertTrue(PBIP_FILE.exists(), "PBIP file does not exist.")
        data = json.loads(PBIP_FILE.read_text(encoding="utf-8"))
        self.assertIn("version", data)
        self.assertIn("artifacts", data)
        self.assertEqual(data["artifacts"][0]["report"]["path"], "phase7_data_quality_sales_dashboard.Report")

    def test_report_pbir_and_report_json(self):
        """Verify definition.pbir and report.json exist and are well-formed."""
        pbir_file = REPORT_DIR / "definition.pbir"
        report_file = REPORT_DIR / "report.json"

        self.assertTrue(pbir_file.exists(), "definition.pbir does not exist.")
        self.assertTrue(report_file.exists(), "report.json does not exist.")

        pbir_data = json.loads(pbir_file.read_text(encoding="utf-8"))
        self.assertIn("datasetReference", pbir_data)
        self.assertEqual(pbir_data["datasetReference"]["byPath"]["path"], "../phase7_data_quality_sales_dashboard.SemanticModel")

        report_data = json.loads(report_file.read_text(encoding="utf-8"))
        self.assertIn("sections", report_data)
        self.assertEqual(len(report_data["sections"]), 3, "Report must define exactly 3 pages.")

        page_names = [s["displayName"] for s in report_data["sections"]]
        self.assertIn("Executive Overview", page_names)
        self.assertIn("Data Quality Analysis", page_names)
        self.assertIn("Sales Analysis", page_names)

        # Ensure visual containers exist on each page
        for section in report_data["sections"]:
            self.assertGreater(len(section["visualContainers"]), 0, f"Page {section['displayName']} has no visual containers.")

    def test_semantic_model_pbism_and_model_bim(self):
        """Verify definition.pbism and model.bim exist and define 6 tables and 24 DAX measures."""
        pbism_file = SEMANTIC_DIR / "definition.pbism"
        bim_file = SEMANTIC_DIR / "model.bim"

        self.assertTrue(pbism_file.exists(), "definition.pbism does not exist.")
        self.assertTrue(bim_file.exists(), "model.bim does not exist.")

        bim_data = json.loads(bim_file.read_text(encoding="utf-8"))
        self.assertIn("model", bim_data)
        self.assertIn("tables", bim_data["model"])

        # Check all 6 tables exist
        table_names = [t["name"] for t in bim_data["model"]["tables"]]
        expected_tables = ["FinalSales", "RawSales", "ValidationIssues", "DQMetrics", "DateTable", "Column List"]
        for expected in expected_tables:
            self.assertIn(expected, table_names, f"Table {expected} missing from model.bim")

        # Check relationships exist
        self.assertIn("relationships", bim_data["model"])
        self.assertGreaterEqual(len(bim_data["model"]["relationships"]), 2)

        # Check measures in FinalSales
        final_sales = next(t for t in bim_data["model"]["tables"] if t["name"] == "FinalSales")
        measures = final_sales.get("measures", [])
        self.assertEqual(len(measures), 24, f"Expected 24 DAX measures in FinalSales, found {len(measures)}.")

        measure_names = [m["name"] for m in measures]
        required_measures = [
            "Total Orders", "Total Revenue", "Total Customers", "Total Products",
            "Total Quantity", "Total Records", "Average Order Value", "Gross Revenue",
            "Gross Quantity", "Data Quality Score", "Raw Records", "Final Records",
            "Record Reduction", "Duplicate Order IDs Before", "Duplicate Order IDs After",
            "Missing Values Before", "Missing Values After", "Validation Issue Count",
            "Error Issue Count", "Warning Issue Count", "Invalid Records",
            "Validation Status", "Missing Raw by Column", "Missing Final by Column"
        ]
        for req in required_measures:
            self.assertIn(req, measure_names, f"DAX measure {req} is missing from FinalSales.")

    def test_powerbi_guide_file(self):
        """Verify reports/phase7_powerbi_guide.md exists and contains complete instructions."""
        self.assertTrue(GUIDE_FILE.exists(), "phase7_powerbi_guide.md does not exist.")
        content = GUIDE_FILE.read_text(encoding="utf-8")
        self.assertIn("Executive Overview", content)
        self.assertIn("Data Quality Analysis", content)
        self.assertIn("Sales Analysis", content)
        self.assertIn("Total Revenue", content)
        self.assertIn("Total Orders", content)
        self.assertIn("98.52%", content)

    def test_launcher_script(self):
        """Verify reports/launch_powerbi.py exists and references PBIP_FILE."""
        self.assertTrue(LAUNCHER_FILE.exists(), "launch_powerbi.py does not exist.")
        content = LAUNCHER_FILE.read_text(encoding="utf-8")
        self.assertIn("phase7_data_quality_sales_dashboard.pbip", content)
        self.assertIn("PBIDesktop.exe", content)

    def test_interactive_dashboard_html(self):
        """Verify reports/phase7_interactive_dashboard.html exists and contains valid structure."""
        self.assertTrue(HTML_FILE.exists(), "phase7_interactive_dashboard.html does not exist.")
        content = HTML_FILE.read_text(encoding="utf-8")
        self.assertIn("Executive Overview", content)
        self.assertIn("Data Quality Analysis", content)
        self.assertIn("Sales Analysis", content)
        self.assertTrue("139,900" in content or "1,39,900" in content)
        self.assertIn("98.52%", content)


if __name__ == "__main__":
    unittest.main()
