# Retail & E-Commerce Sales Performance Dashboard

End-to-end data engineering and business intelligence pipeline built with **Python**, **Oracle Database 21c XE**, and **Power BI**.

## Architecture & Star Schema

![Star Schema Diagram](docs/star_schema.png)

```text
                  +------------------+
                  |    DIM_DATE      |
                  |------------------|
                  | PK date_key      |
                  |    order_date    |
                  |    year_num      |
                  |    month_num     |
                  |    year_month    |
                  +--------+---------+
                           |
+------------------+       |       +------------------+
|  DIM_CUSTOMER    |       |       |   DIM_PRODUCT    |
|------------------|       |       |------------------|
| PK customer_id   +-------+-------+ PK product_id    |
|    customer_name |       |       |    product_name  |
|    age, gender   |       |       |    category      |
+------------------+       |       +------------------+
                           v
                  +------------------+
                  |    FACT_SALES    |
                  |------------------|
| PK order_id      |
                  | FK date_key      |
                  | FK customer_id   |
                  | FK product_id    |
                  | FK region_id     |
                  |    quantity      |
                  |    sales_amount  |
                  |    profit        |
                  +--------+---------+
                           |
                  +--------+---------+
                  |    DIM_REGION    |
                  |------------------|
                  | PK region_id     |
                  |    region        |
                  |    city          |
                  +------------------+
```

## Cross-Layer Reconciliation Summary
| Layer | Record Count | Total Sales | Total Profit | Variance |
| :--- | ---: | ---: | ---: | ---: |
| **Cleaned CSV (`fact_sales.csv`)** | 4,092 | 263,097,049.32 | 49,289,499.01 | Baseline (0.0000%) |
| **Oracle DB (`VW_SALES_DASHBOARD`)** | 4,092 | 263,097,049.32 | 49,289,499.01 | 0.0000% (PASS) |
| **Power BI Dashboard (`.pbix`)** | 4,092 | 263,097,049.32 | 49,289,499.01 | 0.0000% (PASS) |

## Repository Structure
- `scripts/clean_data.py` — Cleans raw CSV data, standardizes dates/text, filters anomalies, and exports Star-Schema CSVs.
- `scripts/load_to_oracle.py` — Automates Oracle DDL creation, foreign-key ordered batch loading, view creation, and reconciliation checks.
- `sql/01_ddl.sql` — Oracle Star-Schema table definitions (`PK` and `FK` constraints).
- `sql/02_analytics_and_views.sql` — Analytical SQL queries (`JOIN`, `GROUP BY`, `RANK()`, `LAG()`, running totals) and `VW_SALES_DASHBOARD` view.
- `powerbi/Sales_Performance_Dashboard.pbix` — Interactive Power BI report with 6 DAX KPIs, 4 slicers, Top 10 products, and regional/date drill-downs.
- `docs/` — Problem statement, KPI definitions, data-quality reconciliation report, and executive insights.
