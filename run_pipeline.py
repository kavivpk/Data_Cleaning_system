"""
run_pipeline.py - Master End-to-End Orchestrator

Project: Data Cleaning and Preprocessing System
Description: Executes the full data processing pipeline across all phases in sequence:
               1. Phase 2: Raw Dataset Verification / Generation
               2. Phase 3: Data Cleaning (Deduplication, Imputation, Typing)
               3. Phase 4: Data Standardization (snake_case, Text Casing, Categories)
               4. Phase 5: Data Validation & QA (Rules, Scores, Issue Logging)
               5. Phase 6: Final Deliverables (CSV, Excel Workbook, Consolidated Report)
               6. Phase 7: Power BI Project & Analytics Dashboard (PBIP, DAX, HTML)
             Stops immediately on error, reports execution time, and validates integrity.
"""

import sys
import time
from pathlib import Path

import pandas as pd


PREREQUISITES = {
    "Phase 2 (raw dataset)": Path("data/raw/sales_dirty.csv"),
    "Phase 3 (cleaned dataset and report)": Path("data/cleaned/sales_cleaned.csv"),
    "Phase 4 (standardized dataset and report)": Path("data/standardized/sales_standardized.csv"),
    "Phase 5 (validation issues and report)": Path("data/validated/validation_issues.csv"),
}


def main() -> None:
    """Execute the end-to-end Data Cleaning and Preprocessing Pipeline."""
    project_root = Path(__file__).resolve().parent

    print("\n" + "=" * 80)
    print("      DATA CLEANING AND PREPROCESSING SYSTEM - END-TO-END PIPELINE")
    print("=" * 80)
    print(f"Project Location: {project_root}")
    print(f"Python Runtime:   {sys.executable} (Version {sys.version.split()[0]})")
    print("=" * 80 + "\n")

    overall_start = time.time()
    completed_stages = 0

    # Phases 2–5 are already completed project artifacts. Verify each gate and
    # its report before Phase 6; rerunning them would rewrite prior phase outputs.
    report_paths = {
        "Phase 3 (cleaned dataset and report)": Path("reports/phase3_cleaning_report.txt"),
        "Phase 4 (standardized dataset and report)": Path("reports/phase4_standardization_report.txt"),
        "Phase 5 (validation issues and report)": Path("reports/phase5_validation_report.txt"),
    }
    try:
        for name, relative_path in PREREQUISITES.items():
            print(f"[{completed_stages + 1}/5] Checking {name}...")
            artifact = project_root / relative_path
            if not artifact.is_file() or artifact.stat().st_size == 0:
                raise FileNotFoundError(f"Required prerequisite missing or empty: {artifact}")
            report = report_paths.get(name)
            if report:
                report_path = project_root / report
                if not report_path.is_file() or report_path.stat().st_size == 0:
                    raise FileNotFoundError(f"Required phase report missing or empty: {report_path}")
            completed_stages += 1
            print(f"      [SUCCESS] Verified {relative_path}")

        standardized = pd.read_csv(project_root / PREREQUISITES["Phase 4 (standardized dataset and report)"])
        issues = pd.read_csv(project_root / PREREQUISITES["Phase 5 (validation issues and report)"])
        if standardized.empty or not {"order_id", "order_date"}.issubset(standardized.columns):
            raise ValueError("Standardized dataset is empty or does not have the expected schema.")
        if "severity" not in issues.columns:
            raise ValueError("Phase 5 issue log is missing its severity column.")
        validation_report = (project_root / report_paths["Phase 5 (validation issues and report)"]).read_text(encoding="utf-8")
        if "OVERALL DATA QUALITY SCORE:" not in validation_report:
            raise ValueError("Phase 5 report does not contain an overall quality score.")

        print("[5/6] Running Phase 6: Final Deliverables & Documentation...")
        from export_final import export_all_final_deliverables
        export_all_final_deliverables()
        for artifact in ("data/final/sales_final.csv", "data/final/sales_final.xlsx",
                         "reports/final_data_quality_report.xlsx", "reports/final_project_report.txt"):
            path = project_root / artifact
            if not path.is_file() or path.stat().st_size == 0:
                raise FileNotFoundError(f"Phase 6 did not create a valid deliverable: {path}")
        completed_stages += 1

        print("[6/6] Running Phase 7: Power BI Project & Analytics Dashboard Generation...")
        from generate_powerbi_project import main as generate_phase7
        generate_phase7()
        for artifact in ("reports/phase7_data_quality_sales_dashboard.pbip",
                         "reports/phase7_data_quality_sales_dashboard.Report/report.json",
                         "reports/phase7_data_quality_sales_dashboard.SemanticModel/model.bim",
                         "reports/launch_powerbi.py",
                         "reports/phase7_interactive_dashboard.html"):
            path = project_root / artifact
            if not path.is_file() or path.stat().st_size == 0:
                raise FileNotFoundError(f"Phase 7 did not create a valid deliverable: {path}")
        completed_stages += 1
    except Exception as exc:
        print(f"\n[FATAL ERROR] Pipeline stopped: {exc}", file=sys.stderr)
        sys.exit(1)

    total_duration = time.time() - overall_start

    print("\n" + "=" * 80)
    print("                 ALL PIPELINE PHASES COMPLETED SUCCESSFULLY!")
    print("=" * 80)
    print(f"Stages Verified/Executed:  {completed_stages}/6 (Phases 2–5 verified; Phases 6–7 executed)")
    print(f"Total Time:       {total_duration:.2f}s")
    print("\nFinal Deliverables Generated:")
    print("  * Final CSV:       data/final/sales_final.csv")
    print("  * Final Excel:     data/final/sales_final.xlsx")
    print("  * Quality Report:  reports/final_data_quality_report.xlsx (5 sheets)")
    print("  * Full Report:     reports/final_project_report.txt")
    print("  * Issues Audit:    data/validated/validation_issues.csv")
    print("  * Power BI Project:reports/phase7_data_quality_sales_dashboard.pbip")
    print("  * Power BI Launch: reports/launch_powerbi.py")
    print("  * Interactive HTML:reports/phase7_interactive_dashboard.html")
    print("=" * 80 + "\n")


if __name__ == "__main__":
    main()
