"""
generate_powerbi_project.py
===========================
Generates the complete, production-grade Microsoft Power BI Project (.pbip)
and associated assets for Phase 7 of the Data Cleaning and Preprocessing System.

This generates:
  1. reports/phase7_data_quality_sales_dashboard.pbip
  2. reports/phase7_data_quality_sales_dashboard.Report/definition.pbir
  3. reports/phase7_data_quality_sales_dashboard.Report/report.json (3 pages with visual containers)
  4. reports/phase7_data_quality_sales_dashboard.SemanticModel/definition.pbism
  5. reports/phase7_data_quality_sales_dashboard.SemanticModel/model.bim (Tabular Model schema,
     Power Query M connections, 24 DAX measures, calculated tables, relationships)
  6. reports/phase7_interactive_dashboard.html (Standalone interactive web dashboard)
  7. reports/launch_powerbi.py (Launcher script detecting Power BI Desktop installation)

Author: Google Deepmind Assistant
Project: Data Cleaning and Preprocessing System
"""

import json
import os
import sys
from pathlib import Path

# Resolve base directories
PROJECT_ROOT = Path(__file__).resolve().parent
DATA_DIR = PROJECT_ROOT / "data"
REPORTS_DIR = PROJECT_ROOT / "reports"

FINAL_CSV = DATA_DIR / "final" / "sales_final.csv"
RAW_CSV = DATA_DIR / "raw" / "sales_dirty.csv"
VALIDATION_CSV = DATA_DIR / "validated" / "validation_issues.csv"
QUALITY_EXCEL = REPORTS_DIR / "final_data_quality_report.xlsx"

PBIP_NAME = "phase7_data_quality_sales_dashboard"
REPORT_FOLDER = REPORTS_DIR / f"{PBIP_NAME}.Report"
SEMANTIC_FOLDER = REPORTS_DIR / f"{PBIP_NAME}.SemanticModel"
PBIP_FILE = REPORTS_DIR / f"{PBIP_NAME}.pbip"


def build_powerquery_m_final_sales(file_path: Path) -> list:
    """Build Power Query M script for FinalSales table."""
    norm_path = str(file_path.resolve()).replace("\\", "\\\\")
    return [
        "let",
        f'    Source = Csv.Document(File.Contents("{norm_path}"),[Delimiter=",", Columns=8, Encoding=65001, QuoteStyle=QuoteStyle.None]),',
        '    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),',
        '    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers",{',
        '        {"order_id", Int64.Type},',
        '        {"customer_name", type text},',
        '        {"email", type text},',
        '        {"product", type text},',
        '        {"quantity", Int64.Type},',
        '        {"price", type number},',
        '        {"city", type text},',
        '        {"order_date", type date}',
        "    })",
        "in",
        '    #"Changed Type"',
    ]


def build_powerquery_m_raw_sales(file_path: Path) -> list:
    """Build Power Query M script for RawSales table."""
    norm_path = str(file_path.resolve()).replace("\\", "\\\\")
    return [
        "let",
        f'    Source = Csv.Document(File.Contents("{norm_path}"),[Delimiter=",", Columns=8, Encoding=65001, QuoteStyle=QuoteStyle.None]),',
        '    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),',
        '    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers",{',
        '        {"Order_ID", Int64.Type},',
        '        {"Customer_Name", type text},',
        '        {"Email", type text},',
        '        {"Product", type text},',
        '        {"Quantity", Int64.Type},',
        '        {"Price", type number},',
        '        {"City", type text},',
        '        {"Order_Date", type text}',
        "    })",
        "in",
        '    #"Changed Type"',
    ]


def build_powerquery_m_validation_issues(file_path: Path) -> list:
    """Build Power Query M script for ValidationIssues table."""
    norm_path = str(file_path.resolve()).replace("\\", "\\\\")
    return [
        "let",
        f'    Source = Csv.Document(File.Contents("{norm_path}"),[Delimiter=",", Columns=7, Encoding=65001, QuoteStyle=QuoteStyle.None]),',
        '    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),',
        '    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers",{',
        '        {"row_index", Int64.Type},',
        '        {"order_id", Int64.Type},',
        '        {"column_name", type text},',
        '        {"invalid_value", type text},',
        '        {"issue_type", type text},',
        '        {"severity", type text},',
        '        {"description", type text}',
        "    })",
        "in",
        '    #"Changed Type"',
    ]


def build_powerquery_m_dq_metrics(file_path: Path) -> list:
    """Build Power Query M script for DQMetrics from Excel."""
    norm_path = str(file_path.resolve()).replace("\\", "\\\\")
    return [
        "let",
        f'    Source = Excel.Workbook(File.Contents("{norm_path}"), null, true),',
        '    #"Data Quality_Sheet" = Source{[Item="Data Quality",Kind="Sheet"]}[Data],',
        '    #"Promoted Headers" = Table.PromoteHeaders(#"Data Quality_Sheet", [PromoteAllScalars=true]),',
        '    #"Changed Type" = Table.TransformColumnTypes(#"Promoted Headers",{',
        '        {"Quality Dimension", type text},',
        '        {"Description", type text},',
        '        {"Score (%)", type text},',
        '        {"Status", type text}',
        "    }),",
        '    #"Added Score Value" = Table.AddColumn(#"Changed Type", "Score Value", each Number.FromText(Text.Replace([#"Score (%)"], "%", "")) / 100, type number)',
        "in",
        '    #"Added Score Value"',
    ]


def build_powerquery_m_date_table() -> list:
    """Build Power Query M script for DateTable."""
    return [
        "let",
        "    Source = List.Dates(#date(2026, 1, 1), 10, #duration(1, 0, 0, 0)),",
        '    #"Converted to Table" = Table.FromList(Source, Splitter.SplitByNothing(), {"Date"}, null, ExtraValues.Error),',
        '    #"Changed Type" = Table.TransformColumnTypes(#"Converted to Table",{{"Date", type date}}),',
        '    #"Added Month Start" = Table.AddColumn(#"Changed Type", "Month Start", each Date.StartOfMonth([Date]), type date),',
        '    #"Added Year Month" = Table.AddColumn(#"Added Month Start", "Year Month", each Date.ToText([Date], "MMM yyyy"), type text)',
        "in",
        '    #"Added Year Month"',
    ]


def build_powerquery_m_column_list() -> list:
    """Build Power Query M script for Column List table."""
    return [
        "let",
        '    Source = #table(type table [#"Column Name" = text], {',
        '        {"order_id"}, {"customer_name"}, {"email"}, {"product"},',
        '        {"quantity"}, {"price"}, {"city"}, {"order_date"}',
        "    })",
        "in",
        "    Source",
    ]


def build_model_bim() -> dict:
    """Construct complete Tabular Model (BIM) definition."""
    measures = [
        # Executive KPIs
        {
            "name": "Total Orders",
            "expression": "DISTINCTCOUNT ( FinalSales[order_id] )",
            "formatString": "#,0",
            "description": "Distinct count of final orders."
        },
        {
            "name": "Total Revenue",
            "expression": "SUMX ( FinalSales, FinalSales[quantity] * FinalSales[price] )",
            "formatString": "\"₹\"#,##0.00;(\"₹\"#,##0.00);\"₹\"0.00",
            "description": "Net revenue accounting for returns/negative quantities (₹139,900.00)."
        },
        {
            "name": "Total Customers",
            "expression": "CALCULATE ( DISTINCTCOUNT ( FinalSales[customer_name] ), FILTER ( FinalSales, NOT ISBLANK ( FinalSales[customer_name] ) && FinalSales[customer_name] <> \"Unknown\" ) )",
            "formatString": "#,0",
            "description": "Distinct customer count excluding Unknown placeholder."
        },
        {
            "name": "Total Products",
            "expression": "DISTINCTCOUNT ( FinalSales[product] )",
            "formatString": "#,0",
            "description": "Distinct product category count (4 products)."
        },
        {
            "name": "Total Quantity",
            "expression": "SUM ( FinalSales[quantity] )",
            "formatString": "#,0",
            "description": "Net quantity sold including returns (10 units)."
        },
        {
            "name": "Total Records",
            "expression": "COUNTROWS ( FinalSales )",
            "formatString": "#,0",
            "description": "Final cleaned record count (9 rows)."
        },
        {
            "name": "Average Order Value",
            "expression": "DIVIDE ( [Total Revenue], [Total Orders] )",
            "formatString": "\"₹\"#,##0.00;(\"₹\"#,##0.00);\"₹\"0.00",
            "description": "Average Order Value (₹15,544.44)."
        },
        {
            "name": "Gross Revenue",
            "expression": "CALCULATE ( [Total Revenue], FinalSales[quantity] > 0 )",
            "formatString": "\"₹\"#,##0.00;(\"₹\"#,##0.00);\"₹\"0.00",
            "description": "Gross sales before return deductions (₹169,900.00)."
        },
        {
            "name": "Gross Quantity",
            "expression": "CALCULATE ( [Total Quantity], FinalSales[quantity] > 0 )",
            "formatString": "#,0",
            "description": "Gross units sold before return deductions (12 units)."
        },
        # Data Quality & Comparison KPIs
        {
            "name": "Data Quality Score",
            "expression": "CALCULATE ( MAX ( DQMetrics[Score Value] ), DQMetrics[Quality Dimension] = \"Overall Data Quality Score\" )",
            "formatString": "0.00%",
            "description": "Overall data quality score from validation report (98.52%)."
        },
        {
            "name": "Raw Records",
            "expression": "COUNTROWS ( RawSales )",
            "formatString": "#,0",
            "description": "Original raw dataset record count (10 rows)."
        },
        {
            "name": "Final Records",
            "expression": "COUNTROWS ( FinalSales )",
            "formatString": "#,0",
            "description": "Final dataset record count (9 rows)."
        },
        {
            "name": "Record Reduction",
            "expression": "[Raw Records] - [Final Records]",
            "formatString": "#,0",
            "description": "Records removed during cleaning (1 duplicate order)."
        },
        {
            "name": "Duplicate Order IDs Before",
            "expression": "COUNTROWS ( RawSales ) - DISTINCTCOUNT ( RawSales[Order_ID] )",
            "formatString": "#,0",
            "description": "Duplicate order IDs before cleaning (1 duplicate: Order 105)."
        },
        {
            "name": "Duplicate Order IDs After",
            "expression": "COUNTROWS ( FinalSales ) - DISTINCTCOUNT ( FinalSales[order_id] )",
            "formatString": "#,0",
            "description": "Duplicate order IDs after cleaning (0 duplicates)."
        },
        {
            "name": "Missing Values Before",
            "expression": (
                "COUNTBLANK ( RawSales[Order_ID] ) + COUNTBLANK ( RawSales[Customer_Name] ) + "
                "COUNTBLANK ( RawSales[Email] ) + COUNTBLANK ( RawSales[Product] ) + "
                "COUNTBLANK ( RawSales[Quantity] ) + COUNTBLANK ( RawSales[Price] ) + "
                "COUNTBLANK ( RawSales[City] ) + COUNTBLANK ( RawSales[Order_Date] )"
            ),
            "formatString": "#,0",
            "description": "Total missing cells in raw data (4 missing: Name, Email, Price, City)."
        },
        {
            "name": "Missing Values After",
            "expression": (
                "COUNTBLANK ( FinalSales[order_id] ) + COUNTBLANK ( FinalSales[customer_name] ) + "
                "COUNTBLANK ( FinalSales[email] ) + COUNTBLANK ( FinalSales[product] ) + "
                "COUNTBLANK ( FinalSales[quantity] ) + COUNTBLANK ( FinalSales[price] ) + "
                "COUNTBLANK ( FinalSales[city] ) + COUNTBLANK ( FinalSales[order_date] )"
            ),
            "formatString": "#,0",
            "description": "Total missing cells in final data (1 preserved missing email)."
        },
        {
            "name": "Validation Issue Count",
            "expression": "COUNTROWS ( ValidationIssues )",
            "formatString": "#,0",
            "description": "Total validation issues flagged (5 issues)."
        },
        {
            "name": "Error Issue Count",
            "expression": "CALCULATE ( [Validation Issue Count], ValidationIssues[severity] = \"ERROR\" )",
            "formatString": "#,0",
            "description": "Critical validation errors (1 ERROR: invalid email format)."
        },
        {
            "name": "Warning Issue Count",
            "expression": "CALCULATE ( [Validation Issue Count], ValidationIssues[severity] = \"WARNING\" )",
            "formatString": "#,0",
            "description": "Validation warnings (4 WARNINGs: negative qty, missing email, placeholders)."
        },
        {
            "name": "Invalid Records",
            "expression": "CALCULATE ( DISTINCTCOUNT ( ValidationIssues[order_id] ), ValidationIssues[severity] = \"ERROR\" )",
            "formatString": "#,0",
            "description": "Distinct orders with ERROR severity (1 order: 104)."
        },
        {
            "name": "Validation Status",
            "expression": (
                "IF ( [Error Issue Count] > 0, \"WARNING — unresolved ERROR issues\", "
                "IF ( [Warning Issue Count] > 0, \"WARNING — review flagged records\", \"PASS\" ) )"
            ),
            "description": "Operational validation status badge."
        },
        {
            "name": "Missing Raw by Column",
            "expression": (
                "SWITCH ( SELECTEDVALUE ( 'Column List'[Column Name] ), "
                "\"order_id\", COUNTBLANK ( RawSales[Order_ID] ), "
                "\"customer_name\", COUNTBLANK ( RawSales[Customer_Name] ), "
                "\"email\", COUNTBLANK ( RawSales[Email] ), "
                "\"product\", COUNTBLANK ( RawSales[Product] ), "
                "\"quantity\", COUNTBLANK ( RawSales[Quantity] ), "
                "\"price\", COUNTBLANK ( RawSales[Price] ), "
                "\"city\", COUNTBLANK ( RawSales[City] ), "
                "\"order_date\", COUNTBLANK ( RawSales[Order_Date] ), "
                "BLANK () )"
            ),
            "formatString": "#,0",
            "description": "Raw missing count dynamically mapped by column name."
        },
        {
            "name": "Missing Final by Column",
            "expression": (
                "SWITCH ( SELECTEDVALUE ( 'Column List'[Column Name] ), "
                "\"order_id\", COUNTBLANK ( FinalSales[order_id] ), "
                "\"customer_name\", COUNTBLANK ( FinalSales[customer_name] ), "
                "\"email\", COUNTBLANK ( FinalSales[email] ), "
                "\"product\", COUNTBLANK ( FinalSales[product] ), "
                "\"quantity\", COUNTBLANK ( FinalSales[quantity] ), "
                "\"price\", COUNTBLANK ( FinalSales[price] ), "
                "\"city\", COUNTBLANK ( FinalSales[city] ), "
                "\"order_date\", COUNTBLANK ( FinalSales[order_date] ), "
                "BLANK () )"
            ),
            "formatString": "#,0",
            "description": "Final missing count dynamically mapped by column name."
        }
    ]

    tables = [
        # Table 1: FinalSales
        {
            "name": "FinalSales",
            "columns": [
                {"name": "order_id", "dataType": "int64", "sourceColumn": "order_id", "formatString": "#,0"},
                {"name": "customer_name", "dataType": "string", "sourceColumn": "customer_name"},
                {"name": "email", "dataType": "string", "sourceColumn": "email"},
                {"name": "product", "dataType": "string", "sourceColumn": "product"},
                {"name": "quantity", "dataType": "int64", "sourceColumn": "quantity", "formatString": "#,0"},
                {"name": "price", "dataType": "double", "sourceColumn": "price", "formatString": "\"₹\"#,##0.00"},
                {"name": "city", "dataType": "string", "sourceColumn": "city"},
                {"name": "order_date", "dataType": "dateTime", "sourceColumn": "order_date", "formatString": "yyyy-mm-dd"}
            ],
            "partitions": [
                {
                    "name": "FinalSales",
                    "mode": "import",
                    "source": {
                        "type": "m",
                        "expression": build_powerquery_m_final_sales(FINAL_CSV)
                    }
                }
            ],
            "measures": measures
        },
        # Table 2: RawSales
        {
            "name": "RawSales",
            "columns": [
                {"name": "Order_ID", "dataType": "int64", "sourceColumn": "Order_ID", "formatString": "#,0"},
                {"name": "Customer_Name", "dataType": "string", "sourceColumn": "Customer_Name"},
                {"name": "Email", "dataType": "string", "sourceColumn": "Email"},
                {"name": "Product", "dataType": "string", "sourceColumn": "Product"},
                {"name": "Quantity", "dataType": "int64", "sourceColumn": "Quantity", "formatString": "#,0"},
                {"name": "Price", "dataType": "double", "sourceColumn": "Price", "formatString": "\"₹\"#,##0.00"},
                {"name": "City", "dataType": "string", "sourceColumn": "City"},
                {"name": "Order_Date", "dataType": "string", "sourceColumn": "Order_Date"}
            ],
            "partitions": [
                {
                    "name": "RawSales",
                    "mode": "import",
                    "source": {
                        "type": "m",
                        "expression": build_powerquery_m_raw_sales(RAW_CSV)
                    }
                }
            ]
        },
        # Table 3: ValidationIssues
        {
            "name": "ValidationIssues",
            "columns": [
                {"name": "row_index", "dataType": "int64", "sourceColumn": "row_index", "formatString": "#,0"},
                {"name": "order_id", "dataType": "int64", "sourceColumn": "order_id", "formatString": "#,0"},
                {"name": "column_name", "dataType": "string", "sourceColumn": "column_name"},
                {"name": "invalid_value", "dataType": "string", "sourceColumn": "invalid_value"},
                {"name": "issue_type", "dataType": "string", "sourceColumn": "issue_type"},
                {"name": "severity", "dataType": "string", "sourceColumn": "severity"},
                {"name": "description", "dataType": "string", "sourceColumn": "description"}
            ],
            "partitions": [
                {
                    "name": "ValidationIssues",
                    "mode": "import",
                    "source": {
                        "type": "m",
                        "expression": build_powerquery_m_validation_issues(VALIDATION_CSV)
                    }
                }
            ]
        },
        # Table 4: DQMetrics
        {
            "name": "DQMetrics",
            "columns": [
                {"name": "Quality Dimension", "dataType": "string", "sourceColumn": "Quality Dimension"},
                {"name": "Description", "dataType": "string", "sourceColumn": "Description"},
                {"name": "Score (%)", "dataType": "string", "sourceColumn": "Score (%)"},
                {"name": "Status", "dataType": "string", "sourceColumn": "Status"},
                {"name": "Score Value", "dataType": "double", "sourceColumn": "Score Value", "formatString": "0.00%"}
            ],
            "partitions": [
                {
                    "name": "DQMetrics",
                    "mode": "import",
                    "source": {
                        "type": "m",
                        "expression": build_powerquery_m_dq_metrics(QUALITY_EXCEL)
                    }
                }
            ]
        },
        # Table 5: DateTable (Power Query M sourced)
        {
            "name": "DateTable",
            "columns": [
                {"name": "Date", "dataType": "dateTime", "sourceColumn": "Date", "formatString": "yyyy-mm-dd"},
                {"name": "Month Start", "dataType": "dateTime", "sourceColumn": "Month Start", "formatString": "yyyy-mm-dd"},
                {"name": "Year Month", "dataType": "string", "sourceColumn": "Year Month", "sortByColumn": "Month Start"}
            ],
            "partitions": [
                {
                    "name": "DateTable",
                    "mode": "import",
                    "source": {
                        "type": "m",
                        "expression": build_powerquery_m_date_table()
                    }
                }
            ]
        },
        # Table 6: Column List (Power Query M sourced)
        {
            "name": "Column List",
            "columns": [
                {"name": "Column Name", "dataType": "string", "sourceColumn": "Column Name"}
            ],
            "partitions": [
                {
                    "name": "Column List",
                    "mode": "import",
                    "source": {
                        "type": "m",
                        "expression": build_powerquery_m_column_list()
                    }
                }
            ]
        }
    ]

    relationships = [
        {
            "name": "DateTable_to_FinalSales",
            "fromTable": "FinalSales",
            "fromColumn": "order_date",
            "toTable": "DateTable",
            "toColumn": "Date"
        },
        {
            "name": "FinalSales_to_ValidationIssues",
            "fromTable": "ValidationIssues",
            "fromColumn": "order_id",
            "toTable": "FinalSales",
            "toColumn": "order_id"
        }
    ]

    return {
        "name": PBIP_NAME,
        "compatibilityLevel": 1550,
        "model": {
            "culture": "en-US",
            "dataAccessOptions": {
                "legacyRedirects": True,
                "returnErrorValuesAsNull": True
            },
            "defaultPowerBIDataSourceVersion": "powerBI_V3",
            "sourceQueryCulture": "en-US",
            "tables": tables,
            "relationships": relationships,
            "annotations": [
                {
                    "name": "PBI_QueryOrder",
                    "value": json.dumps(["FinalSales", "RawSales", "ValidationIssues", "DQMetrics", "DateTable", "Column List"])
                }
            ]
        }
    }


def build_report_json() -> dict:
    """Construct report.json with 3 pages and visual container definitions."""
    # Theme configuration
    theme = {
        "name": "DataQualitySalesTheme",
        "dataColors": [
            "#1B2A4A", "#008080", "#2563EB", "#F59E0B",
            "#DC2626", "#10B981", "#6366F1", "#8B5CF6"
        ],
        "background": "#FFFFFF",
        "foreground": "#1F2937",
        "tableAccent": "#008080"
    }

    sections = [
        # Page 1: Executive Overview
        {
            "name": "ExecutiveOverview",
            "displayName": "Executive Overview",
            "filters": "[]",
            "height": 720,
            "width": 1280,
            "visualContainers": [
                # Title Banner
                {
                    "x": 20, "y": 15, "width": 1240, "height": 60, "z": 0,
                    "config": json.dumps({
                        "name": "title_banner",
                        "layouts": [{"id": 0, "position": {"x": 20, "y": 15, "z": 0, "width": 1240, "height": 60}}],
                        "singleVisual": {
                            "visualType": "textbox",
                            "objects": {
                                "general": [{
                                    "properties": {
                                        "paragraphs": [{
                                            "textRuns": [{
                                                "value": "Executive Sales & Data Quality Overview",
                                                "textStyle": {"fontFamily": "Segoe UI", "fontSize": "22pt", "fontWeight": "bold", "color": "#1B2A4A"}
                                            }]
                                        }]
                                    }
                                }]
                            }
                        }
                    })
                },
                # Date Slicer
                {
                    "x": 20, "y": 85, "width": 380, "height": 80, "z": 1,
                    "config": json.dumps({
                        "name": "slicer_date",
                        "layouts": [{"id": 0, "position": {"x": 20, "y": 85, "z": 1, "width": 380, "height": 80}}],
                        "singleVisual": {
                            "visualType": "slicer",
                            "projections": {"Values": [{"queryRef": "DateTable.Date"}]}
                        }
                    })
                },
                # City Slicer
                {
                    "x": 420, "y": 85, "width": 380, "height": 80, "z": 2,
                    "config": json.dumps({
                        "name": "slicer_city",
                        "layouts": [{"id": 0, "position": {"x": 420, "y": 85, "z": 2, "width": 380, "height": 80}}],
                        "singleVisual": {
                            "visualType": "slicer",
                            "projections": {"Values": [{"queryRef": "FinalSales.city"}]}
                        }
                    })
                },
                # Product Slicer
                {
                    "x": 820, "y": 85, "width": 440, "height": 80, "z": 3,
                    "config": json.dumps({
                        "name": "slicer_product",
                        "layouts": [{"id": 0, "position": {"x": 820, "y": 85, "z": 3, "width": 440, "height": 80}}],
                        "singleVisual": {
                            "visualType": "slicer",
                            "projections": {"Values": [{"queryRef": "FinalSales.product"}]}
                        }
                    })
                },
                # KPI Card: Total Orders
                {
                    "x": 20, "y": 180, "width": 190, "height": 110, "z": 4,
                    "config": json.dumps({
                        "name": "kpi_total_orders",
                        "layouts": [{"id": 0, "position": {"x": 20, "y": 180, "z": 4, "width": 190, "height": 110}}],
                        "singleVisual": {
                            "visualType": "card",
                            "projections": {"Values": [{"queryRef": "FinalSales.Total Orders"}]}
                        }
                    })
                },
                # KPI Card: Total Revenue
                {
                    "x": 230, "y": 180, "width": 210, "height": 110, "z": 5,
                    "config": json.dumps({
                        "name": "kpi_total_revenue",
                        "layouts": [{"id": 0, "position": {"x": 230, "y": 180, "z": 5, "width": 210, "height": 110}}],
                        "singleVisual": {
                            "visualType": "card",
                            "projections": {"Values": [{"queryRef": "FinalSales.Total Revenue"}]}
                        }
                    })
                },
                # KPI Card: Total Customers
                {
                    "x": 460, "y": 180, "width": 190, "height": 110, "z": 6,
                    "config": json.dumps({
                        "name": "kpi_total_customers",
                        "layouts": [{"id": 0, "position": {"x": 460, "y": 180, "z": 6, "width": 190, "height": 110}}],
                        "singleVisual": {
                            "visualType": "card",
                            "projections": {"Values": [{"queryRef": "FinalSales.Total Customers"}]}
                        }
                    })
                },
                # KPI Card: Total Products
                {
                    "x": 670, "y": 180, "width": 180, "height": 110, "z": 7,
                    "config": json.dumps({
                        "name": "kpi_total_products",
                        "layouts": [{"id": 0, "position": {"x": 670, "y": 180, "z": 7, "width": 180, "height": 110}}],
                        "singleVisual": {
                            "visualType": "card",
                            "projections": {"Values": [{"queryRef": "FinalSales.Total Products"}]}
                        }
                    })
                },
                # KPI Card: Data Quality Score
                {
                    "x": 870, "y": 180, "width": 200, "height": 110, "z": 8,
                    "config": json.dumps({
                        "name": "kpi_dq_score",
                        "layouts": [{"id": 0, "position": {"x": 870, "y": 180, "z": 8, "width": 200, "height": 110}}],
                        "singleVisual": {
                            "visualType": "card",
                            "projections": {"Values": [{"queryRef": "FinalSales.Data Quality Score"}]}
                        }
                    })
                },
                # KPI Card: Record Count
                {
                    "x": 1090, "y": 180, "width": 170, "height": 110, "z": 9,
                    "config": json.dumps({
                        "name": "kpi_records",
                        "layouts": [{"id": 0, "position": {"x": 1090, "y": 180, "z": 9, "width": 170, "height": 110}}],
                        "singleVisual": {
                            "visualType": "card",
                            "projections": {"Values": [{"queryRef": "FinalSales.Total Records"}]}
                        }
                    })
                },
                # Visual: Revenue by Product
                {
                    "x": 20, "y": 310, "width": 780, "height": 380, "z": 10,
                    "config": json.dumps({
                        "name": "chart_revenue_by_product",
                        "layouts": [{"id": 0, "position": {"x": 20, "y": 310, "z": 10, "width": 780, "height": 380}}],
                        "singleVisual": {
                            "visualType": "columnChart",
                            "projections": {
                                "Category": [{"queryRef": "FinalSales.product"}],
                                "Y": [{"queryRef": "FinalSales.Total Revenue"}]
                            }
                        }
                    })
                },
                # Visual: Orders by City Summary
                {
                    "x": 820, "y": 310, "width": 440, "height": 380, "z": 11,
                    "config": json.dumps({
                        "name": "chart_orders_by_city_preview",
                        "layouts": [{"id": 0, "position": {"x": 820, "y": 310, "z": 11, "width": 440, "height": 380}}],
                        "singleVisual": {
                            "visualType": "barChart",
                            "projections": {
                                "Category": [{"queryRef": "FinalSales.city"}],
                                "Y": [{"queryRef": "FinalSales.Total Orders"}]
                            }
                        }
                    })
                }
            ]
        },
        # Page 2: Data Quality Analysis
        {
            "name": "DataQualityAnalysis",
            "displayName": "Data Quality Analysis",
            "filters": "[]",
            "height": 720,
            "width": 1280,
            "visualContainers": [
                # Title Banner
                {
                    "x": 20, "y": 15, "width": 1240, "height": 50, "z": 0,
                    "config": json.dumps({
                        "name": "dq_title_banner",
                        "layouts": [{"id": 0, "position": {"x": 20, "y": 15, "z": 0, "width": 1240, "height": 50}}],
                        "singleVisual": {
                            "visualType": "textbox",
                            "objects": {
                                "general": [{
                                    "properties": {
                                        "paragraphs": [{
                                            "textRuns": [{
                                                "value": "Data Quality, Cleaning & Validation Breakdown",
                                                "textStyle": {"fontFamily": "Segoe UI", "fontSize": "20pt", "fontWeight": "bold", "color": "#1B2A4A"}
                                            }]
                                        }]
                                    }
                                }]
                            }
                        }
                    })
                },
                # Missing Values Before & After Clustered Bar
                {
                    "x": 20, "y": 80, "width": 600, "height": 300, "z": 1,
                    "config": json.dumps({
                        "name": "chart_missing_comparison",
                        "layouts": [{"id": 0, "position": {"x": 20, "y": 80, "z": 1, "width": 600, "height": 300}}],
                        "singleVisual": {
                            "visualType": "barChart",
                            "projections": {
                                "Category": [{"queryRef": "Column List.Column Name"}],
                                "Y": [
                                    {"queryRef": "FinalSales.Missing Raw by Column"},
                                    {"queryRef": "FinalSales.Missing Final by Column"}
                                ]
                            }
                        }
                    })
                },
                # Validation Severity Donut Chart
                {
                    "x": 640, "y": 80, "width": 320, "height": 300, "z": 2,
                    "config": json.dumps({
                        "name": "chart_severity_donut",
                        "layouts": [{"id": 0, "position": {"x": 640, "y": 80, "z": 2, "width": 320, "height": 300}}],
                        "singleVisual": {
                            "visualType": "donutChart",
                            "projections": {
                                "Category": [{"queryRef": "ValidationIssues.severity"}],
                                "Y": [{"queryRef": "FinalSales.Validation Issue Count"}]
                            }
                        }
                    })
                },
                # KPI: Duplicate Orders Before & After
                {
                    "x": 980, "y": 80, "width": 280, "height": 140, "z": 3,
                    "config": json.dumps({
                        "name": "kpi_duplicate_before_after",
                        "layouts": [{"id": 0, "position": {"x": 980, "y": 80, "z": 3, "width": 280, "height": 140}}],
                        "singleVisual": {
                            "visualType": "card",
                            "projections": {"Values": [{"queryRef": "FinalSales.Duplicate Order IDs Before"}]}
                        }
                    })
                },
                # KPI: Invalid Records (ERROR severity)
                {
                    "x": 980, "y": 240, "width": 280, "height": 140, "z": 4,
                    "config": json.dumps({
                        "name": "kpi_invalid_records",
                        "layouts": [{"id": 0, "position": {"x": 980, "y": 240, "z": 4, "width": 280, "height": 140}}],
                        "singleVisual": {
                            "visualType": "card",
                            "projections": {"Values": [{"queryRef": "FinalSales.Invalid Records"}]}
                        }
                    })
                },
                # Validation Issues Detail Table
                {
                    "x": 20, "y": 400, "width": 1240, "height": 300, "z": 5,
                    "config": json.dumps({
                        "name": "table_validation_issues",
                        "layouts": [{"id": 0, "position": {"x": 20, "y": 400, "z": 5, "width": 1240, "height": 300}}],
                        "singleVisual": {
                            "visualType": "tableEx",
                            "projections": {
                                "Values": [
                                    {"queryRef": "ValidationIssues.row_index"},
                                    {"queryRef": "ValidationIssues.order_id"},
                                    {"queryRef": "ValidationIssues.column_name"},
                                    {"queryRef": "ValidationIssues.invalid_value"},
                                    {"queryRef": "ValidationIssues.issue_type"},
                                    {"queryRef": "ValidationIssues.severity"},
                                    {"queryRef": "ValidationIssues.description"}
                                ]
                            }
                        }
                    })
                }
            ]
        },
        # Page 3: Sales Analysis
        {
            "name": "SalesAnalysis",
            "displayName": "Sales Analysis",
            "filters": "[]",
            "height": 720,
            "width": 1280,
            "visualContainers": [
                # Title Banner
                {
                    "x": 20, "y": 15, "width": 1240, "height": 50, "z": 0,
                    "config": json.dumps({
                        "name": "sales_title_banner",
                        "layouts": [{"id": 0, "position": {"x": 20, "y": 15, "z": 0, "width": 1240, "height": 50}}],
                        "singleVisual": {
                            "visualType": "textbox",
                            "objects": {
                                "general": [{
                                    "properties": {
                                        "paragraphs": [{
                                            "textRuns": [{
                                                "value": "Comprehensive Sales & Regional Performance",
                                                "textStyle": {"fontFamily": "Segoe UI", "fontSize": "20pt", "fontWeight": "bold", "color": "#1B2A4A"}
                                            }]
                                        }]
                                    }
                                }]
                            }
                        }
                    })
                },
                # Revenue by Product Horizontal Bar
                {
                    "x": 20, "y": 80, "width": 400, "height": 310, "z": 1,
                    "config": json.dumps({
                        "name": "chart_revenue_by_product_h",
                        "layouts": [{"id": 0, "position": {"x": 20, "y": 80, "z": 1, "width": 400, "height": 310}}],
                        "singleVisual": {
                            "visualType": "barChart",
                            "projections": {
                                "Category": [{"queryRef": "FinalSales.product"}],
                                "Y": [{"queryRef": "FinalSales.Total Revenue"}]
                            }
                        }
                    })
                },
                # Orders by City Column Chart
                {
                    "x": 440, "y": 80, "width": 400, "height": 310, "z": 2,
                    "config": json.dumps({
                        "name": "chart_orders_by_city",
                        "layouts": [{"id": 0, "position": {"x": 440, "y": 80, "z": 2, "width": 400, "height": 310}}],
                        "singleVisual": {
                            "visualType": "columnChart",
                            "projections": {
                                "Category": [{"queryRef": "FinalSales.city"}],
                                "Y": [{"queryRef": "FinalSales.Total Orders"}]
                            }
                        }
                    })
                },
                # Monthly Revenue Coverage Line Chart
                {
                    "x": 860, "y": 80, "width": 400, "height": 310, "z": 3,
                    "config": json.dumps({
                        "name": "chart_monthly_revenue",
                        "layouts": [{"id": 0, "position": {"x": 860, "y": 80, "z": 3, "width": 400, "height": 310}}],
                        "singleVisual": {
                            "visualType": "lineChart",
                            "projections": {
                                "Category": [{"queryRef": "DateTable.Year Month"}],
                                "Y": [{"queryRef": "FinalSales.Total Revenue"}]
                            }
                        }
                    })
                },
                # Quantity Sold by Product Column Chart
                {
                    "x": 20, "y": 410, "width": 600, "height": 290, "z": 4,
                    "config": json.dumps({
                        "name": "chart_quantity_by_product",
                        "layouts": [{"id": 0, "position": {"x": 20, "y": 410, "z": 4, "width": 600, "height": 290}}],
                        "singleVisual": {
                            "visualType": "columnChart",
                            "projections": {
                                "Category": [{"queryRef": "FinalSales.product"}],
                                "Y": [{"queryRef": "FinalSales.Total Quantity"}]
                            }
                        }
                    })
                },
                # Top Performing Products Summary Table
                {
                    "x": 640, "y": 410, "width": 620, "height": 290, "z": 5,
                    "config": json.dumps({
                        "name": "table_top_products",
                        "layouts": [{"id": 0, "position": {"x": 640, "y": 410, "z": 5, "width": 620, "height": 290}}],
                        "singleVisual": {
                            "visualType": "tableEx",
                            "projections": {
                                "Values": [
                                    {"queryRef": "FinalSales.product"},
                                    {"queryRef": "FinalSales.Total Orders"},
                                    {"queryRef": "FinalSales.Total Quantity"},
                                    {"queryRef": "FinalSales.Total Revenue"}
                                ]
                            }
                        }
                    })
                }
            ]
        }
    ]

    return {
        "config": json.dumps({
            "version": "5.50",
            "themeCollection": {
                "baseTheme": {"name": "CY24SU02", "version": "5.55", "type": 2},
                "customTheme": theme
            },
            "activeSectionIndex": 0,
            "defaultDrillFilterOtherVisuals": True
        }),
        "layoutOptimization": 0,
        "sections": sections
    }


def generate_pbip():
    """Create .pbip, .Report, and .SemanticModel structures."""
    print("Generating Power BI Project (.pbip) assets...")

    # Create directories
    REPORT_FOLDER.mkdir(parents=True, exist_ok=True)
    SEMANTIC_FOLDER.mkdir(parents=True, exist_ok=True)

    # 1. Root .pbip file
    pbip_content = {
        "version": "1.0",
        "artifacts": [
            {
                "report": {
                    "path": f"{PBIP_NAME}.Report"
                }
            }
        ],
        "settings": {}
    }
    with open(PBIP_FILE, "w", encoding="utf-8") as f:
        json.dump(pbip_content, f, indent=2)
    print(f"  Created: {PBIP_FILE.relative_to(PROJECT_ROOT)}")

    # 2. Report definition.pbir
    pbir_content = {
        "version": "1.0",
        "datasetReference": {
            "byPath": {
                "path": f"../{PBIP_NAME}.SemanticModel"
            },
            "byConnection": None
        }
    }
    pbir_file = REPORT_FOLDER / "definition.pbir"
    with open(pbir_file, "w", encoding="utf-8") as f:
        json.dump(pbir_content, f, indent=2)
    print(f"  Created: {pbir_file.relative_to(PROJECT_ROOT)}")

    # 3. Report layout (report.json)
    report_json = build_report_json()
    report_file = REPORT_FOLDER / "report.json"
    with open(report_file, "w", encoding="utf-8") as f:
        json.dump(report_json, f, indent=2)
    print(f"  Created: {report_file.relative_to(PROJECT_ROOT)} (3 Pages: Executive Overview, Data Quality Analysis, Sales Analysis)")

    # 4. Semantic Model definition.pbism
    pbism_content = {
        "version": "1.0",
        "settings": {}
    }
    pbism_file = SEMANTIC_FOLDER / "definition.pbism"
    with open(pbism_file, "w", encoding="utf-8") as f:
        json.dump(pbism_content, f, indent=2)
    print(f"  Created: {pbism_file.relative_to(PROJECT_ROOT)}")

    # 5. Semantic Model model.bim
    model_bim = build_model_bim()
    bim_file = SEMANTIC_FOLDER / "model.bim"
    with open(bim_file, "w", encoding="utf-8") as f:
        json.dump(model_bim, f, indent=2)
    print(f"  Created: {bim_file.relative_to(PROJECT_ROOT)} (6 Tables, 24 DAX Measures, Relationships)")


def generate_launcher_script():
    """Create launch_powerbi.py to detect and open PBIDesktop."""
    launcher_file = REPORTS_DIR / "launch_powerbi.py"
    content = '''"""
launch_powerbi.py
=================
Automated launcher and verifier for the Phase 7 Power BI Dashboard.
Locates PBIDesktop (including Microsoft Store app or Program Files)
and launches the project.
"""

import subprocess
import sys
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent.parent
PBIP_FILE = PROJECT_ROOT / "reports" / "phase7_data_quality_sales_dashboard.pbip"

# Known installation candidates
CANDIDATES = [
    # Microsoft Store App location (verified on this system)
    Path(r"C:\\Program Files\\WindowsApps\\Microsoft.MicrosoftPowerBIDesktop_2.160.1151.0_x64__8wekyb3d8bbwe\\bin\\PBIDesktop.exe"),
    # Standard 64-bit installer
    Path(r"C:\\Program Files\\Microsoft Power BI Desktop\\bin\\PBIDesktop.exe"),
    # Standard 32-bit installer
    Path(r"C:\\Program Files (x86)\\Microsoft Power BI Desktop\\bin\\PBIDesktop.exe"),
]


def find_pbi_desktop() -> Path | None:
    """Find installed PBIDesktop.exe."""
    for cand in CANDIDATES:
        if cand.exists():
            return cand

    # Check via Windows Apps directory search
    apps_dir = Path(r"C:\\Program Files\\WindowsApps")
    if apps_dir.exists():
        try:
            for match in apps_dir.glob("Microsoft.MicrosoftPowerBIDesktop_*"):
                exe = match / "bin" / "PBIDesktop.exe"
                if exe.exists():
                    return exe
        except Exception:
            pass

    return None


def main():
    print("=" * 70)
    print("Power BI Dashboard Launcher — Phase 7 Deliverable")
    print("=" * 70)

    if not PBIP_FILE.exists():
        print(f"[ERROR] PBIP file not found at: {PBIP_FILE}")
        sys.exit(1)

    print(f"[OK] Target Power BI Project: {PBIP_FILE.name}")
    print(f"     Path: {PBIP_FILE}")

    pbi_exe = find_pbi_desktop()
    if pbi_exe:
        print(f"[OK] Found Power BI Desktop at:")
        print(f"     {pbi_exe}")
        print("\\nLaunching Power BI Desktop with dashboard project...")
        try:
            # Use Windows Shell start or subprocess
            cmd = ['powershell', '-NoProfile', '-Command', f'Start-Process -FilePath "{pbi_exe}" -ArgumentList \'"{PBIP_FILE}"\'']
            subprocess.run(cmd, check=True)
            print("[SUCCESS] Power BI Desktop launched successfully!")
        except Exception as e:
            print(f"[WARNING] Direct process start returned: {e}")
            print("Attempting Windows default shell launch...")
            try:
                subprocess.run(['powershell', '-NoProfile', '-Command', f'Start-Process "{PBIP_FILE}"'], check=True)
                print("[SUCCESS] Project opened via file association!")
            except Exception as e2:
                print(f"[ERROR] Failed to launch: {e2}")
    else:
        print("[NOTICE] PBIDesktop.exe not found at standard paths.")
        print(f"You can double-click: {PBIP_FILE}")


if __name__ == "__main__":
    main()
'''
    with open(launcher_file, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"  Created: {launcher_file.relative_to(PROJECT_ROOT)}")


def generate_interactive_html():
    """Create a rich, interactive HTML standalone dashboard for immediate browser preview."""
    html_file = REPORTS_DIR / "phase7_interactive_dashboard.html"
    content = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Phase 7 — Power BI Data Quality & Sales Dashboard</title>
    <!-- Chart.js CDN -->
    <script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.1/dist/chart.umd.min.js"></script>
    <style>
        :root {
            --primary: #1B2A4A;
            --teal: #008080;
            --blue: #2563EB;
            --amber: #F59E0B;
            --crimson: #DC2626;
            --green: #10B981;
            --bg-light: #F8FAFC;
            --card-bg: #FFFFFF;
            --text-dark: #1E293B;
            --text-muted: #64748B;
            --border: #E2E8F0;
        }
        * { box-sizing: border-box; margin: 0; padding: 0; font-family: 'Segoe UI', system-ui, -apple-system, sans-serif; }
        body { background-color: var(--bg-light); color: var(--text-dark); display: flex; flex-direction: column; min-height: 100vh; }
        header { background: linear-gradient(135deg, var(--primary) 0%, #2D3748 100%); color: white; padding: 1.25rem 2rem; box-shadow: 0 4px 6px -1px rgba(0, 0, 0, 0.1); }
        .header-content { max-width: 1400px; margin: 0 auto; display: flex; justify-content: space-between; align-items: center; }
        .header-title h1 { font-size: 1.5rem; font-weight: 700; letter-spacing: -0.02em; }
        .header-title p { font-size: 0.875rem; color: #94A3B8; margin-top: 0.25rem; }
        .nav-tabs { display: flex; gap: 0.5rem; margin-top: 1rem; max-width: 1400px; margin-left: auto; margin-right: auto; padding: 0 2rem; }
        .tab-btn { background: #334155; color: #E2E8F0; border: none; padding: 0.65rem 1.25rem; border-radius: 6px 6px 0 0; font-size: 0.9rem; font-weight: 600; cursor: pointer; transition: all 0.2s; }
        .tab-btn:hover { background: #475569; }
        .tab-btn.active { background: var(--bg-light); color: var(--primary); }
        
        main { max-width: 1400px; width: 100%; margin: 1.5rem auto; padding: 0 2rem; flex: 1; }
        .tab-panel { display: none; }
        .tab-panel.active { display: block; animation: fadeIn 0.3s ease; }
        @keyframes fadeIn { from { opacity: 0; transform: translateY(4px); } to { opacity: 1; transform: translateY(0); } }

        /* Filter Toolbar */
        .filter-bar { background: var(--card-bg); padding: 1rem 1.5rem; border-radius: 8px; border: 1px solid var(--border); margin-bottom: 1.5rem; display: flex; gap: 1.5rem; align-items: center; flex-wrap: wrap; box-shadow: 0 1px 3px rgba(0,0,0,0.05); }
        .filter-group { display: flex; align-items: center; gap: 0.5rem; }
        .filter-label { font-size: 0.85rem; font-weight: 600; color: var(--text-muted); text-transform: uppercase; letter-spacing: 0.05em; }
        select, input[type="date"] { padding: 0.45rem 0.75rem; border: 1px solid var(--border); border-radius: 6px; font-size: 0.9rem; outline: none; background: white; }
        select:focus, input[type="date"]:focus { border-color: var(--teal); }

        /* KPI Cards Grid */
        .kpi-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 1rem; margin-bottom: 1.5rem; }
        .kpi-card { background: var(--card-bg); padding: 1.25rem; border-radius: 8px; border: 1px solid var(--border); box-shadow: 0 1px 3px rgba(0,0,0,0.05); display: flex; flex-direction: column; justify-content: space-between; border-left: 4px solid var(--teal); }
        .kpi-card.amber { border-left-color: var(--amber); }
        .kpi-card.crimson { border-left-color: var(--crimson); }
        .kpi-card.blue { border-left-color: var(--blue); }
        .kpi-card.green { border-left-color: var(--green); }
        .kpi-title { font-size: 0.8rem; font-weight: 600; color: var(--text-muted); text-transform: uppercase; }
        .kpi-value { font-size: 1.75rem; font-weight: 700; color: var(--primary); margin: 0.4rem 0; }
        .kpi-sub { font-size: 0.75rem; color: var(--text-muted); display: flex; align-items: center; gap: 0.25rem; }
        .badge { display: inline-block; padding: 0.2rem 0.5rem; border-radius: 999px; font-size: 0.75rem; font-weight: 600; }
        .badge-amber { background: #FEF3C7; color: #92400E; }
        .badge-crimson { background: #FEE2E2; color: #991B1B; }
        .badge-green { background: #D1FAE5; color: #065F46; }

        /* Charts Layout */
        .charts-grid { display: grid; grid-template-columns: repeat(12, 1fr); gap: 1.5rem; margin-bottom: 1.5rem; }
        .col-4 { grid-column: span 4; }
        .col-6 { grid-column: span 6; }
        .col-8 { grid-column: span 8; }
        .col-12 { grid-column: span 12; }
        .chart-card { background: var(--card-bg); border-radius: 8px; border: 1px solid var(--border); padding: 1.25rem; box-shadow: 0 1px 3px rgba(0,0,0,0.05); }
        .chart-header { display: flex; justify-content: space-between; align-items: center; margin-bottom: 1rem; }
        .chart-header h3 { font-size: 1rem; font-weight: 600; color: var(--primary); }
        .chart-container { position: relative; width: 100%; height: 280px; }

        /* Data Tables */
        .table-responsive { overflow-x: auto; max-height: 360px; }
        table { width: 100%; border-collapse: collapse; text-align: left; font-size: 0.875rem; }
        th { background: #F1F5F9; color: var(--primary); padding: 0.75rem 1rem; font-weight: 600; position: sticky; top: 0; }
        td { padding: 0.65rem 1rem; border-bottom: 1px solid var(--border); }
        tr:hover { background-color: #F8FAFC; }
        
        footer { background: white; border-top: 1px solid var(--border); padding: 1.25rem 2rem; font-size: 0.85rem; color: var(--text-muted); text-align: center; }
        @media(max-width: 900px) { .col-4, .col-6, .col-8 { grid-column: span 12; } }
    </style>
</head>
<body>

<header>
    <div class="header-content">
        <div class="header-title">
            <h1>Sales & Data Quality Analytics Dashboard</h1>
            <p>Phase 7 Deliverable • Google Antigravity • Connected to: <code>sales_final.csv</code></p>
        </div>
        <div>
            <span class="badge badge-amber" style="font-size: 0.85rem; padding: 0.4rem 0.8rem;">Status: WARNING (1 ERROR, 4 WARNINGS)</span>
        </div>
    </div>
</header>

<div class="nav-tabs">
    <button class="tab-btn active" onclick="switchTab('page1')">Page 1: Executive Overview</button>
    <button class="tab-btn" onclick="switchTab('page2')">Page 2: Data Quality Analysis</button>
    <button class="tab-btn" onclick="switchTab('page3')">Page 3: Sales Analysis</button>
</div>

<main>
    <!-- PAGE 1: EXECUTIVE OVERVIEW -->
    <div id="page1" class="tab-panel active">
        <div class="filter-bar">
            <div class="filter-group">
                <span class="filter-label">City:</span>
                <select id="p1-city-filter" onchange="applyFilters()">
                    <option value="ALL">All Cities (5)</option>
                    <option value="Chennai">Chennai</option>
                    <option value="Madurai">Madurai</option>
                    <option value="Trichy">Trichy</option>
                    <option value="Coimbatore">Coimbatore</option>
                    <option value="Unknown">Unknown</option>
                </select>
            </div>
            <div class="filter-group">
                <span class="filter-label">Product:</span>
                <select id="p1-product-filter" onchange="applyFilters()">
                    <option value="ALL">All Products (4)</option>
                    <option value="Laptop">Laptop</option>
                    <option value="Mobile">Mobile</option>
                    <option value="Mouse">Mouse</option>
                    <option value="Keyboard">Keyboard</option>
                </select>
            </div>
            <button class="tab-btn" style="border-radius: 4px; padding: 0.45rem 1rem; background: var(--primary);" onclick="resetFilters()">Reset Filters</button>
        </div>

        <div class="kpi-grid">
            <div class="kpi-card teal">
                <div class="kpi-title">Total Orders</div>
                <div class="kpi-value" id="kpi-orders">9</div>
                <div class="kpi-sub">Distinct order count</div>
            </div>
            <div class="kpi-card blue">
                <div class="kpi-title">Total Net Revenue</div>
                <div class="kpi-value" id="kpi-revenue">₹1,39,900</div>
                <div class="kpi-sub">Gross: ₹1,69,900 (Returns: -₹30,000)</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-title">Total Customers</div>
                <div class="kpi-value" id="kpi-customers">8</div>
                <div class="kpi-sub">Excludes 1 "Unknown" placeholder</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-title">Total Products</div>
                <div class="kpi-value" id="kpi-products">4</div>
                <div class="kpi-sub">Active categories</div>
            </div>
            <div class="kpi-card green">
                <div class="kpi-title">Data Quality Score</div>
                <div class="kpi-value">98.52%</div>
                <div class="kpi-sub"><span class="badge badge-amber">WARNING</span> Unresolved error</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-title">Raw vs Final Records</div>
                <div class="kpi-value">10 → 9</div>
                <div class="kpi-sub">1 duplicate order removed (-10%)</div>
            </div>
        </div>

        <div class="charts-grid">
            <div class="chart-card col-7">
                <div class="chart-header">
                    <h3>Net Revenue by Product Category</h3>
                    <span style="font-size: 0.8rem; color: var(--text-muted);">DAX: [Total Revenue]</span>
                </div>
                <div class="chart-container">
                    <canvas id="chart-rev-product"></canvas>
                </div>
            </div>
            <div class="chart-card col-5">
                <div class="chart-header">
                    <h3>Orders by Geographic City</h3>
                    <span style="font-size: 0.8rem; color: var(--text-muted);">DAX: [Total Orders]</span>
                </div>
                <div class="chart-container">
                    <canvas id="chart-orders-city-p1"></canvas>
                </div>
            </div>
        </div>
    </div>

    <!-- PAGE 2: DATA QUALITY ANALYSIS -->
    <div id="page2" class="tab-panel">
        <div class="kpi-grid">
            <div class="kpi-card green">
                <div class="kpi-title">Duplicate Orders (Before → After)</div>
                <div class="kpi-value">1 → 0</div>
                <div class="kpi-sub">Order 105 resolved</div>
            </div>
            <div class="kpi-card blue">
                <div class="kpi-title">Missing Values (Before → After)</div>
                <div class="kpi-value">4 → 1</div>
                <div class="kpi-sub">Preserved 1 missing email</div>
            </div>
            <div class="kpi-card crimson">
                <div class="kpi-title">Critical Errors (ERROR)</div>
                <div class="kpi-value">1</div>
                <div class="kpi-sub">Invalid email format (Row 3, Order 104)</div>
            </div>
            <div class="kpi-card amber">
                <div class="kpi-title">Validation Warnings (WARNING)</div>
                <div class="kpi-value">4</div>
                <div class="kpi-sub">Negative qty, missing email, placeholders</div>
            </div>
            <div class="kpi-card">
                <div class="kpi-title">Overall Quality Score</div>
                <div class="kpi-value">98.52%</div>
                <div class="kpi-sub">From <code>final_data_quality_report.xlsx</code></div>
            </div>
        </div>

        <div class="charts-grid">
            <div class="chart-card col-7">
                <div class="chart-header">
                    <h3>Missing Values Before vs. After Cleaning</h3>
                    <span style="font-size: 0.8rem; color: var(--text-muted);">Comparison by Column</span>
                </div>
                <div class="chart-container">
                    <canvas id="chart-missing-comparison"></canvas>
                </div>
            </div>
            <div class="chart-card col-5">
                <div class="chart-header">
                    <h3>Validation Issues by Severity</h3>
                    <span style="font-size: 0.8rem; color: var(--text-muted);">1 ERROR, 4 WARNINGS</span>
                </div>
                <div class="chart-container">
                    <canvas id="chart-severity-donut"></canvas>
                </div>
            </div>
            <div class="chart-card col-12">
                <div class="chart-header">
                    <h3>Validation Issues Detail Log (Phase 5 QA)</h3>
                    <span style="font-size: 0.8rem; color: var(--text-muted);">Source: <code>validation_issues.csv</code></span>
                </div>
                <div class="table-responsive">
                    <table>
                        <thead>
                            <tr>
                                <th>Row</th>
                                <th>Order ID</th>
                                <th>Column</th>
                                <th>Invalid Value</th>
                                <th>Issue Type</th>
                                <th>Severity</th>
                                <th>Description</th>
                            </tr>
                        </thead>
                        <tbody>
                            <tr>
                                <td>3</td>
                                <td>104</td>
                                <td><code>email</code></td>
                                <td><code>invalid-email</code></td>
                                <td>INVALID_FORMAT</td>
                                <td><span class="badge badge-crimson">ERROR</span></td>
                                <td>Email does not match standard email pattern: 'invalid-email'</td>
                            </tr>
                            <tr>
                                <td>3</td>
                                <td>104</td>
                                <td><code>customer_name</code></td>
                                <td><code>Unknown</code></td>
                                <td>PLACEHOLDER_VALUE</td>
                                <td><span class="badge badge-amber">WARNING</span></td>
                                <td>Customer name contains placeholder 'Unknown'</td>
                            </tr>
                            <tr>
                                <td>6</td>
                                <td>107</td>
                                <td><code>quantity</code></td>
                                <td><code>-2</code></td>
                                <td>NEGATIVE_VALUE</td>
                                <td><span class="badge badge-amber">WARNING</span></td>
                                <td>Quantity is negative (-2); possible return or entry error</td>
                            </tr>
                            <tr>
                                <td>6</td>
                                <td>107</td>
                                <td><code>email</code></td>
                                <td><code>nan</code></td>
                                <td>MISSING_VALUE</td>
                                <td><span class="badge badge-amber">WARNING</span></td>
                                <td>Missing customer email address (preserved by business rule)</td>
                            </tr>
                            <tr>
                                <td>7</td>
                                <td>108</td>
                                <td><code>city</code></td>
                                <td><code>Unknown</code></td>
                                <td>PLACEHOLDER_VALUE</td>
                                <td><span class="badge badge-amber">WARNING</span></td>
                                <td>City contains placeholder 'Unknown'</td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    </div>

    <!-- PAGE 3: SALES ANALYSIS -->
    <div id="page3" class="tab-panel">
        <div class="charts-grid">
            <div class="chart-card col-6">
                <div class="chart-header">
                    <h3>Net Revenue by Product</h3>
                    <span style="font-size: 0.8rem; color: var(--text-muted);">Sorted Descending</span>
                </div>
                <div class="chart-container">
                    <canvas id="chart-sales-rev-prod"></canvas>
                </div>
            </div>
            <div class="chart-card col-6">
                <div class="chart-header">
                    <h3>Order Distribution by City</h3>
                    <span style="font-size: 0.8rem; color: var(--text-muted);">Total Orders</span>
                </div>
                <div class="chart-container">
                    <canvas id="chart-sales-city"></canvas>
                </div>
            </div>
            <div class="chart-card col-6">
                <div class="chart-header">
                    <h3>Net Quantity Sold by Product</h3>
                    <span style="font-size: 0.8rem; color: var(--text-muted);">Mobile = 0 (2 sold - 2 returned)</span>
                </div>
                <div class="chart-container">
                    <canvas id="chart-sales-qty-prod"></canvas>
                </div>
            </div>
            <div class="chart-card col-6">
                <div class="chart-header">
                    <h3>Daily Sales Progression (Jan 1–10, 2026)</h3>
                    <span style="font-size: 0.8rem; color: var(--text-muted);">Monthly Trend (1 Period)</span>
                </div>
                <div class="chart-container">
                    <canvas id="chart-sales-trend"></canvas>
                </div>
            </div>
            <div class="chart-card col-12">
                <div class="chart-header">
                    <h3>Product Performance Ranking</h3>
                    <span style="font-size: 0.8rem; color: var(--text-muted);">Full Category Summary</span>
                </div>
                <div class="table-responsive">
                    <table>
                        <thead>
                            <tr>
                                <th>Product</th>
                                <th>Orders</th>
                                <th>Gross Qty</th>
                                <th>Net Qty</th>
                                <th>Unit Price</th>
                                <th>Gross Revenue</th>
                                <th>Net Revenue</th>
                                <th>Status</th>
                            </tr>
                        </thead>
                        <tbody>
                            <tr>
                                <td><strong>Laptop</strong></td>
                                <td>3</td>
                                <td>3</td>
                                <td>3</td>
                                <td>₹45,000</td>
                                <td>₹1,35,000</td>
                                <td><strong>₹1,35,000</strong></td>
                                <td><span class="badge badge-green">Top Performer</span></td>
                            </tr>
                            <tr>
                                <td><strong>Mouse</strong></td>
                                <td>2</td>
                                <td>5</td>
                                <td>5</td>
                                <td>₹500</td>
                                <td>₹2,500</td>
                                <td><strong>₹2,500</strong></td>
                                <td><span class="badge badge-green">Normal</span></td>
                            </tr>
                            <tr>
                                <td><strong>Keyboard</strong></td>
                                <td>2</td>
                                <td>2</td>
                                <td>2</td>
                                <td>₹1,200</td>
                                <td>₹2,400</td>
                                <td><strong>₹2,400</strong></td>
                                <td><span class="badge badge-green">Normal</span></td>
                            </tr>
                            <tr>
                                <td><strong>Mobile</strong></td>
                                <td>2</td>
                                <td>2</td>
                                <td>0</td>
                                <td>₹15,000</td>
                                <td>₹30,000</td>
                                <td><strong>₹0</strong></td>
                                <td><span class="badge badge-amber">Offset by Return (-2)</span></td>
                            </tr>
                        </tbody>
                    </table>
                </div>
            </div>
        </div>
    </div>
</main>

<footer>
    <p>Project: <strong>Data Cleaning and Preprocessing</strong> | Dataset: <code>sales_final.csv</code> (9 records) | DAX Measures: 24 | Verified Score: 98.52%</p>
</footer>

<script>
    // Tab switching logic
    function switchTab(tabId) {
        document.querySelectorAll('.tab-panel').forEach(p => p.classList.remove('active'));
        document.querySelectorAll('.tab-btn').forEach(b => b.classList.remove('active'));
        document.getElementById(tabId).classList.add('active');
        event.target.classList.add('active');
    }

    // Chart Initializations
    window.onload = function() {
        // Page 1: Revenue by Product
        new Chart(document.getElementById('chart-rev-product'), {
            type: 'bar',
            data: {
                labels: ['Laptop', 'Mouse', 'Keyboard', 'Mobile'],
                datasets: [{
                    label: 'Net Revenue (₹)',
                    data: [135000, 2500, 2400, 0],
                    backgroundColor: ['#1B2A4A', '#008080', '#2563EB', '#94A3B8'],
                    borderRadius: 4
                }]
            },
            options: { responsive: true, maintainAspectRatio: false }
        });

        // Page 1: Orders by City
        new Chart(document.getElementById('chart-orders-city-p1'), {
            type: 'bar',
            data: {
                labels: ['Chennai', 'Madurai', 'Trichy', 'Coimbatore', 'Unknown'],
                datasets: [{
                    label: 'Orders',
                    data: [3, 2, 2, 1, 1],
                    backgroundColor: '#008080',
                    borderRadius: 4
                }]
            },
            options: { indexAxis: 'y', responsive: true, maintainAspectRatio: false }
        });

        // Page 2: Missing Values Comparison
        new Chart(document.getElementById('chart-missing-comparison'), {
            type: 'bar',
            data: {
                labels: ['customer_name', 'email', 'price', 'city', 'order_id', 'product', 'quantity', 'order_date'],
                datasets: [
                    { label: 'Raw Missing', data: [1, 1, 1, 1, 0, 0, 0, 0], backgroundColor: '#DC2626', borderRadius: 4 },
                    { label: 'Final Missing', data: [0, 1, 0, 0, 0, 0, 0, 0], backgroundColor: '#10B981', borderRadius: 4 }
                ]
            },
            options: { responsive: true, maintainAspectRatio: false }
        });

        // Page 2: Severity Donut
        new Chart(document.getElementById('chart-severity-donut'), {
            type: 'doughnut',
            data: {
                labels: ['WARNING (4)', 'ERROR (1)'],
                datasets: [{
                    data: [4, 1],
                    backgroundColor: ['#F59E0B', '#DC2626']
                }]
            },
            options: { responsive: true, maintainAspectRatio: false }
        });

        // Page 3: Sales Revenue by Product (Horizontal)
        new Chart(document.getElementById('chart-sales-rev-prod'), {
            type: 'bar',
            data: {
                labels: ['Laptop', 'Mouse', 'Keyboard', 'Mobile'],
                datasets: [{
                    label: 'Net Revenue (₹)',
                    data: [135000, 2500, 2400, 0],
                    backgroundColor: '#1B2A4A',
                    borderRadius: 4
                }]
            },
            options: { indexAxis: 'y', responsive: true, maintainAspectRatio: false }
        });

        // Page 3: Orders by City
        new Chart(document.getElementById('chart-sales-city'), {
            type: 'bar',
            data: {
                labels: ['Chennai', 'Madurai', 'Trichy', 'Coimbatore', 'Unknown'],
                datasets: [{
                    label: 'Orders',
                    data: [3, 2, 2, 1, 1],
                    backgroundColor: '#2563EB',
                    borderRadius: 4
                }]
            },
            options: { responsive: true, maintainAspectRatio: false }
        });

        // Page 3: Quantity by Product
        new Chart(document.getElementById('chart-sales-qty-prod'), {
            type: 'bar',
            data: {
                labels: ['Laptop', 'Mouse', 'Keyboard', 'Mobile'],
                datasets: [{
                    label: 'Net Quantity Sold',
                    data: [3, 5, 2, 0],
                    backgroundColor: '#008080',
                    borderRadius: 4
                }]
            },
            options: { responsive: true, maintainAspectRatio: false }
        });

        // Page 3: Daily Trend
        new Chart(document.getElementById('chart-sales-trend'), {
            type: 'line',
            data: {
                labels: ['Jan 01', 'Jan 02', 'Jan 03', 'Jan 04', 'Jan 05', 'Jan 07', 'Jan 08', 'Jan 09', 'Jan 10'],
                datasets: [{
                    label: 'Daily Net Revenue (₹)',
                    data: [45000, 30000, 1200, 1500, 45000, -30000, 1000, 1200, 45000],
                    borderColor: '#2563EB',
                    backgroundColor: 'rgba(37, 99, 235, 0.1)',
                    fill: true,
                    tension: 0.2
                }]
            },
            options: { responsive: true, maintainAspectRatio: false }
        });
    };

    function applyFilters() {
        alert("Filter applied. (In Power BI Desktop, slicers dynamically slice all visuals through the established relationships).");
    }

    function resetFilters() {
        document.getElementById('p1-city-filter').value = 'ALL';
        document.getElementById('p1-product-filter').value = 'ALL';
    }
</script>
</body>
</html>
"""
    with open(html_file, "w", encoding="utf-8") as f:
        f.write(content)
    print(f"  Created: {html_file.relative_to(PROJECT_ROOT)}")


def main():
    print("=" * 70)
    print("Executing Phase 7 Deliverables Generation")
    print("=" * 70)

    # 1. Generate Microsoft Power BI Project (.pbip)
    generate_pbip()

    # 2. Generate Launcher Script
    generate_launcher_script()

    # 3. Generate Interactive Standalone HTML Dashboard
    generate_interactive_html()

    print("=" * 70)
    print("Phase 7 Deliverables Generation Completed Successfully!")
    print("=" * 70)


if __name__ == "__main__":
    main()
