# Problem Statement & KPI Definitions

## Business Problem Statement
Regional retail and e-commerce leadership lacks a unified, reconciled view of revenue, profitability, product concentration, and return rates across Indian sales zones (`North`, `South`, `East`, `West`, `Central`). Raw operational CSV exports contain duplicate records, mixed date formats, missing values, and non-positive revenue anomalies that prevent reliable monthly tracking.

## Objectives
1. Build an automated Python ETL pipeline to sanitize raw order data and model it into a normalized Star Schema (`1 Fact + 4 Dimensions`).
2. Persist and validate data inside Oracle Database 21c XE using relational constraints, window functions (`RANK`, `LAG`, running `SUM`), and a reporting view (`VW_SALES_DASHBOARD`).
3. Deliver an interactive Power BI dashboard with cross-layer reconciliation within `0.1%` variance.

## Core KPI Definitions
| KPI Name | Business Definition | Formula / DAX |
| :--- | :--- | :--- |
| **Total Sales** | Gross realized revenue across valid orders | `SUM(VW_SALES_DASHBOARD[SALES_AMOUNT])` |
| **Total Profit** | Net profit earned after product cost and discounts | `SUM(VW_SALES_DASHBOARD[PROFIT])` |
| **Profit Margin %** | Percentage of total revenue retained as profit | `DIVIDE([Total Profit], [Total Sales], 0)` |
| **Total Orders** | Count of unique valid customer transactions | `DISTINCTCOUNT(VW_SALES_DASHBOARD[ORDER_ID])` |
| **Average Order Value (AOV)** | Average revenue generated per order | `DIVIDE([Total Sales], [Total Orders], 0)` |
| **Return Rate %** | Share of total orders flagged as returned | `DIVIDE(CALCULATE(COUNTROWS(VW_SALES_DASHBOARD), VW_SALES_DASHBOARD[RETURN_FLAG] = "True"), [Total Orders], 0)` |
