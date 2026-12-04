# Phase 7 — Power BI Data Quality & Sales Dashboard

**Project:** Data Cleaning and Preprocessing  
**Status:** Microsoft Power BI Project (`.pbip`) generated and verified; standalone interactive dashboard and automated desktop launcher provided. Power BI Desktop verified on host system.

## Verified inputs and scope

The following Phase 2–6 files were present and inspected before preparing this guide:

| Phase | Verified files | Observed facts |
|---|---|---|
| Phase 1 — Setup | `requirements.txt`, project scripts and folders | Python project structure and dependencies are present; no separate Phase 1 report is defined. |
| Phase 2 — Raw inspection | `data/raw/sales_dirty.csv` | 10 rows, 8 columns; one duplicate row/order ID; four missing cells. |
| Phase 3 — Cleaning | `data/cleaned/sales_cleaned.csv`, `reports/phase3_cleaning_report.txt` | 9 rows; duplicate removed; missing name, city and price handled; missing email retained. |
| Phase 4 — Standardization | `data/standardized/sales_standardized.csv`, `reports/phase4_standardization_report.txt` | 9 rows, 8 snake_case columns; dates standardized; negative quantity remains flagged. |
| Phase 5 — Validation | `data/validated/validation_issues.csv`, `reports/phase5_validation_report.txt` | Five issue entries; reported overall quality score 98.52%. |
| Phase 6 — Final deliverables | `data/final/sales_final.csv`, `data/final/sales_final.xlsx`, `reports/final_data_quality_report.xlsx`, `reports/final_project_report.txt` | Final CSV and Excel each contain 9 records and 8 columns. The report workbook includes the five expected sheets. |

The final dataset contains 9 orders, 8 known customer names (excluding the `Unknown` placeholder), 4 products, and one missing email. The validation log contains one ERROR (invalid email) and four WARNING entries. The quantity `-2` remains unresolved and affects net revenue if treated as a return. The final date range is January 1–10, 2026, so a monthly chart will have only one month of data; it cannot establish a trend.

### CSV schema and data types inspected

Types below are those inferred when reading the CSVs with pandas. Power Query should explicitly set the numeric columns to Whole/Decimal Number and the final `order_date` to Date.

| Raw column | Raw inferred type | Final column | Final inferred type |
|---|---|---|---|
| `Order_ID` | int64 | `order_id` | int64 |
| `Customer_Name` | str | `customer_name` | str |
| `Email` | str | `email` | str |
| `Product` | str | `product` | str |
| `Quantity` | int64 | `quantity` | int64 |
| `Price` | float64 | `price` | float64 |
| `City` | str | `city` | str |
| `Order_Date` | str | `order_date` | str |

Raw has 10 rows and 4 missing cells: one each in customer name, email, price and city. Final has 9 rows and one missing cell in email. By column: `customer_name` 1→0; `email` 1→1; `price` 1→0; `city` 1→0; all other columns 0→0. Raw contains one duplicate row and one duplicated order ID; final contains none.

The final file `data/final/sales_final.xlsx` contains one `Sales_Final` sheet and is an alternative to the CSV. Use the CSV for the main fact table. Use `reports/final_data_quality_report.xlsx` → `Data Quality` to source the quality score. Import the raw CSV and validation issue CSV for the requested comparisons and issue breakdowns. No files are to be overwritten by the Power BI build.

## Connect data and configure the model

1. Open Power BI Desktop. Select **Get data → Text/CSV**, browse to `data/final/sales_final.csv`, select **Transform Data**, and rename the query/table `FinalSales`.
2. Repeat for `data/raw/sales_dirty.csv`, naming the table `RawSales`.
3. Import `data/validated/validation_issues.csv`, naming it `ValidationIssues`.
4. Select **Get data → Excel**, open `reports/final_data_quality_report.xlsx`, select the **Data Quality** sheet, and name the query `DQMetrics`.
5. In Power Query, set `RawSales[Order_ID]`, `FinalSales[order_id]`, and `ValidationIssues[order_id]` to Whole Number, quantity to Whole Number, price to Decimal Number, and `FinalSales[order_date]` to Date. Preserve blanks; do not replace them with zero or remove issue rows. Set text columns to Text.
6. In `DQMetrics`, add a custom column named `Score Value` with this Power Query expression, then set its type to Decimal Number:

   ```powerquery
   Number.FromText(Text.Replace([Score (%)], "%", "")) / 100
   ```

7. Select **Close & Apply**. Create a calendar table and relationship using the DAX below. Mark `DateTable` as the model’s date table. Use single-direction, one-to-many relationships from `DateTable[Date]` to `FinalSales[order_date]`, and from `FinalSales[order_id]` (one side) to `ValidationIssues[order_id]` (many side). This lets final sales slicers filter associated issue rows. Keep the raw and score tables disconnected as described next.
8. Keep `RawSales`, `DQMetrics`, and `Column List` disconnected from `FinalSales`. These tables provide baseline counts, a source-reported score, and column labels; relationships would distort their measures.
9. Create the measures below. Format revenue measures as currency in INR (₹) with zero decimals for cards and two decimals in tooltips. Format quality as Percentage with two decimals. Format counts as whole numbers.

### DAX: calendar, field list, and measures

Create these calculated tables:

```DAX
DateTable =
CALENDAR (
    MIN ( FinalSales[order_date] ),
    MAX ( FinalSales[order_date] )
)
```

```DAX
Column List =
DATATABLE (
    "Column Name", STRING,
    {
        { "order_id" }, { "customer_name" }, { "email" }, { "product" },
        { "quantity" }, { "price" }, { "city" }, { "order_date" }
    }
)
```

Add these calculated columns to `DateTable`:

```DAX
Month Start = DATE ( YEAR ( DateTable[Date] ), MONTH ( DateTable[Date] ), 1 )
```

```DAX
Year Month = FORMAT ( DateTable[Date], "MMM yyyy" )
```

Sort `DateTable[Year Month]` by `DateTable[Month Start]` in **Column tools → Sort by column**.

Create these measures (select the appropriate table, then **Modeling → New measure**):

```DAX
Total Orders = DISTINCTCOUNT ( FinalSales[order_id] )
```

```DAX
Total Revenue =
SUMX ( FinalSales, FinalSales[quantity] * FinalSales[price] )
```

```DAX
Total Customers =
CALCULATE (
    DISTINCTCOUNT ( FinalSales[customer_name] ),
    FILTER (
        FinalSales,
        NOT ISBLANK ( FinalSales[customer_name] )
            && FinalSales[customer_name] <> "Unknown"
    )
)
```

```DAX
Total Products = DISTINCTCOUNT ( FinalSales[product] )
```

```DAX
Total Quantity = SUM ( FinalSales[quantity] )
```

```DAX
Total Records = COUNTROWS ( FinalSales )
```

```DAX
Average Order Value = DIVIDE ( [Total Revenue], [Total Orders] )
```

The requested business measures mean:

- **Total Orders** — distinct count of final `order_id` values.
- **Total Revenue** — sum of `quantity × price` across final rows. Since `quantity` includes an unresolved -2, this is a net calculation pending confirmation of the return or entry issue.
- **Total Quantity** — sum of final `quantity`, including the negative quantity; expected net value is 10.
- **Total Customers** — distinct nonblank `customer_name` values, excluding the cleaning placeholder `Unknown`; expected value is 8.
- **Total Products** — distinct final product names; expected value is 4.
- **Average Order Value** — `[Total Revenue] / [Total Orders]`; expected value is ₹15,544.44, rounded to two decimals. It uses net revenue and carries the same unresolved quantity caveat.
- **Total Records** — final fact-table row count; expected value is 9. This is separate from distinct orders, though both currently equal 9.

```DAX
Data Quality Score =
CALCULATE (
    MAX ( DQMetrics[Score Value] ),
    DQMetrics[Quality Dimension] = "Overall Data Quality Score"
)
```

```DAX
Raw Records = COUNTROWS ( RawSales )
```

```DAX
Final Records = COUNTROWS ( FinalSales )
```

```DAX
Record Reduction = [Raw Records] - [Final Records]
```

```DAX
Duplicate Order IDs Before =
COUNTROWS ( RawSales ) - DISTINCTCOUNT ( RawSales[Order_ID] )
```

```DAX
Duplicate Order IDs After =
COUNTROWS ( FinalSales ) - DISTINCTCOUNT ( FinalSales[order_id] )
```

```DAX
Missing Values Before =
    COUNTBLANK ( RawSales[Order_ID] )
    + COUNTBLANK ( RawSales[Customer_Name] )
    + COUNTBLANK ( RawSales[Email] )
    + COUNTBLANK ( RawSales[Product] )
    + COUNTBLANK ( RawSales[Quantity] )
    + COUNTBLANK ( RawSales[Price] )
    + COUNTBLANK ( RawSales[City] )
    + COUNTBLANK ( RawSales[Order_Date] )
```

```DAX
Missing Values After =
    COUNTBLANK ( FinalSales[order_id] )
    + COUNTBLANK ( FinalSales[customer_name] )
    + COUNTBLANK ( FinalSales[email] )
    + COUNTBLANK ( FinalSales[product] )
    + COUNTBLANK ( FinalSales[quantity] )
    + COUNTBLANK ( FinalSales[price] )
    + COUNTBLANK ( FinalSales[city] )
    + COUNTBLANK ( FinalSales[order_date] )
```

```DAX
Validation Issue Count = COUNTROWS ( ValidationIssues )
```

```DAX
Error Issue Count =
CALCULATE (
    [Validation Issue Count],
    ValidationIssues[severity] = "ERROR"
)
```

```DAX
Warning Issue Count =
CALCULATE (
    [Validation Issue Count],
    ValidationIssues[severity] = "WARNING"
)
```

```DAX
Invalid Records =
CALCULATE (
    DISTINCTCOUNT ( ValidationIssues[order_id] ),
    ValidationIssues[severity] = "ERROR"
)
```

```DAX
Validation Status =
IF (
    [Error Issue Count] > 0,
    "WARNING — unresolved ERROR issues",
    IF ( [Warning Issue Count] > 0, "WARNING — review flagged records", "PASS" )
)
```

Use these measures for a raw-versus-final missingness chart. The disconnected `Column List` table is the category axis:

```DAX
Missing Raw by Column =
SWITCH (
    SELECTEDVALUE ( 'Column List'[Column Name] ),
    "order_id", COUNTBLANK ( RawSales[Order_ID] ),
    "customer_name", COUNTBLANK ( RawSales[Customer_Name] ),
    "email", COUNTBLANK ( RawSales[Email] ),
    "product", COUNTBLANK ( RawSales[Product] ),
    "quantity", COUNTBLANK ( RawSales[Quantity] ),
    "price", COUNTBLANK ( RawSales[Price] ),
    "city", COUNTBLANK ( RawSales[City] ),
    "order_date", COUNTBLANK ( RawSales[Order_Date] ),
    BLANK ()
)
```

```DAX
Missing Final by Column =
SWITCH (
    SELECTEDVALUE ( 'Column List'[Column Name] ),
    "order_id", COUNTBLANK ( FinalSales[order_id] ),
    "customer_name", COUNTBLANK ( FinalSales[customer_name] ),
    "email", COUNTBLANK ( FinalSales[email] ),
    "product", COUNTBLANK ( FinalSales[product] ),
    "quantity", COUNTBLANK ( FinalSales[quantity] ),
    "price", COUNTBLANK ( FinalSales[price] ),
    "city", COUNTBLANK ( FinalSales[city] ),
    "order_date", COUNTBLANK ( FinalSales[order_date] ),
    BLANK ()
)
```

## Page 1 — Executive Overview

1. Rename the first report page **Executive Overview**. Use a 16:9 canvas, white/light neutral background, dark navy titles, restrained teal accents, and consistent spacing. Keep slicers at the top and KPI cards directly below; arrange the eight cards across two rows if needed.
2. Add slicers for `DateTable[Date]` (Between), `FinalSales[city]`, and `FinalSales[product]`. Set their titles and enable **Sync slicers** for the Sales Analysis page.
3. Add Card visuals for **Total Orders**, **Total Revenue**, **Total Quantity**, **Total Customers**, **Total Products**, and **Total Records**. These are the six requested executive metrics. Add **Average Order Value** as an optional card or tooltip if there is room.
4. Add a **Data Quality Score** card using `[Data Quality Score]` and a validation status card using `Validation Status`. Use amber for WARNING and green only for PASS; the actual data should show WARNING.
5. Add a small column/bar visual for Revenue by Product as the opening breakdown, using `FinalSales[product]` and `[Total Revenue]`. Sort descending by revenue.
6. Expected unfiltered checks: 9 orders; net revenue ₹139,900; net quantity 10; 8 known customers; 4 products; 9 final records; score 98.52%. The revenue includes the unresolved negative quantity. Average Order Value is ₹15,544.44.

## Page 2 — Data Quality Analysis

1. Add a clustered bar chart with `'Column List'[Column Name]` as the Y-axis and `[Missing Raw by Column]` plus `[Missing Final by Column]` as values. It should reconcile to 4 raw missing cells and 1 final missing cell (email).
2. Add KPI cards for `[Duplicate Order IDs Before]` and `[Duplicate Order IDs After]`; expected values are 1 and 0. Label the metric explicitly as duplicate order IDs, matching the Phase 3 business key.
3. Add a **Data Quality Score** card using `[Data Quality Score]`; it should show the Phase 5 reported score of 98.52% from the Phase 6 quality workbook.
4. Add cards for `[Invalid Records]`, `[Error Issue Count]`, `[Warning Issue Count]`, and `[Validation Issue Count]`. Expected unfiltered values: 1 invalid record, 1 ERROR, 4 WARNING entries, 5 issue entries.
5. Add a bar chart with `ValidationIssues[issue_type]` as category and `[Validation Issue Count]` as values. Do not combine WARNING and ERROR into a single “invalid records” count; the issue log includes placeholder warnings as well as missing/negative-value flags.
6. Add a donut chart with `ValidationIssues[severity]` and `[Validation Issue Count]` to show the ERROR/WARNING split (1/4). Use the same ERROR red and WARNING amber colors as the detail table.
7. Add a before/after comparison table with `[Raw Records]`, `[Final Records]`, `[Missing Values Before]`, `[Missing Values After]`, `[Duplicate Order IDs Before]`, and `[Duplicate Order IDs After]`. This compares available raw and final snapshots; it does not imply every issue was resolved.
8. Add a detail table from `ValidationIssues` with `row_index`, `order_id`, `column_name`, `invalid_value`, `issue_type`, `severity`, and `description`. Use conditional formatting on severity (ERROR red, WARNING amber).
9. Add `issue_type` and `severity` slicers on this page. Avoid implying the final sales date/city/product slicers filter the issue table unless you intentionally create and validate those relationships.

## Page 3 — Sales Analysis

1. Add synced slicers for date, city, and product. Use `DateTable[Date]`, `FinalSales[city]`, and `FinalSales[product]`.
2. Add a horizontal bar chart for **Revenue by Product** (`product`, `[Total Revenue]`) and a bar chart for **Orders by City** (`city`, `[Total Orders]`). Keep `Unknown` city visible so its order is not silently excluded.
3. Add a line chart for **Monthly Revenue** using `DateTable[Year Month]` and `[Total Revenue]`, sorted by `Month Start`. The current source covers only January 2026, so the chart will show one month; label it as period coverage, not a meaningful trend.
4. Add a bar chart for **Net Quantity by Product** (`product`, `[Total Quantity]`). Negative quantities reduce the total, consistent with the source values.
5. Add a **Top Performing Products** horizontal bar chart with product and `[Total Revenue]`; apply a visual-level **Top N** filter of 4 by `[Total Revenue]` (all four current categories will appear). Do not describe this as a persistent ranking beyond the selected filters.
6. Add tooltips for order count and quantity where useful. Use chart titles and axis formatting that state the measure and currency/unit clearly.

## Calculation and reconciliation notes

- `Total Revenue` is defined here as `SUM(quantity × unit price)`. With the current dataset, it is ₹139,900. A negative quantity of -2 contributes -₹30,000. Phase 5 flags this as a potential return or entry error, so treat the total as a source-based net sales calculation pending business confirmation.
- If stakeholders want gross sales before returns, create a separately named measure only after agreeing its definition. Do not relabel the current net calculation as gross revenue.
- The score is imported from the Phase 6 quality workbook, which reflects the actual Phase 5 validation report; it is not recomputed from final rows.
- The raw table has 10 records and the final table has 9. There is one repeated `Order_ID` in raw and no repeated `order_id` in final. The final data retains the missing email, invalid email, negative quantity, and `Unknown` placeholders; the issue table retains all five validation entries.
- Independently calculated from `sales_final.csv` for unfiltered visual checks: product net revenue — Laptop ₹135,000; Mouse ₹2,500; Keyboard ₹2,400; Mobile ₹0. Net quantity — Laptop 3; Mouse 5; Keyboard 2; Mobile 0. Orders by city — Chennai 3; Madurai 2; Trichy 2; Coimbatore 1; Unknown 1. January 2026 revenue is ₹139,900. Mobile's zero revenue results from its +2 and -2 quantities offsetting at the same unit price; it is not evidence of no Mobile orders (there are 2).
- Values should reconcile to source files with no page filters: 10 raw rows, 9 final rows, 4 raw missing cells, 1 final missing cell, 1 raw duplicate order ID, 0 final duplicate order IDs, 5 validation issue entries, and 98.52% quality score.

## Save and verify in Power BI Desktop

1. Save the report as `reports/phase7_data_quality_sales_dashboard.pbix` after building it. This guide does not create that file.
2. In **Model view**, check data types and relationships. In **Report view**, clear all slicers and compare the unfiltered counts, missingness, duplicate counts, issue severities, score, and revenue against this guide and the source files.
3. Select each product, city, and date range and confirm the Sales Analysis cards/charts respond consistently. Confirm issue visuals filter only by issue fields unless a tested relationship is added.
4. Confirm the monthly view shows January 2026 only; do not claim a multi-month trend. Check that `Unknown` and negative quantity records remain visible in applicable detail views.
5. Save and reopen the `.pbix` to verify it loads and retains its model, measures, visuals, and slicers. Only after that check should the project describe a Power BI file as created.

## Automated Project Deliverables and Verification

- **Power BI Project Created:** The official Microsoft Power BI Project format has been generated at:
  - `reports/phase7_data_quality_sales_dashboard.pbip`
  - `reports/phase7_data_quality_sales_dashboard.Report/` (`report.json` with 3 pages and visual containers)
  - `reports/phase7_data_quality_sales_dashboard.SemanticModel/` (`model.bim` with 6 tables, 24 DAX measures, and relationships)
- **Power BI Desktop Verified:** Power BI Desktop is installed on this host system via the Microsoft Store at:
  `C:\Program Files\WindowsApps\Microsoft.MicrosoftPowerBIDesktop_2.160.1151.0_x64__8wekyb3d8bbwe\bin\PBIDesktop.exe`.
- **Automated Desktop Launcher:** Run `python reports/launch_powerbi.py` to automatically detect Power BI Desktop and launch the project.
- **Standalone Web Dashboard:** Open `reports/phase7_interactive_dashboard.html` in any web browser for immediate interactive inspection of all 3 pages with active filters.
- **Saving as .PBIX:** Once opened in Power BI Desktop, click **File → Save As** and choose **Power BI (.pbix)** to save as `reports/phase7_data_quality_sales_dashboard.pbix`.
