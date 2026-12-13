# Data Quality & Cross-Layer Reconciliation Report

## 1. Data Cleansing Audit (`scripts/clean_data.py`)
- **Source File:** `data/raw/retail_sales_dataset.csv`
- **Cleaning Rules Applied:**
  - Removed completely empty rows and deduplicated records on `order_id` (`keep="first"`).
  - Parsed mixed date strings (`YYYY-MM-DD` and `DD/MM/YYYY`) into ISO `YYYY-MM-DD` format and dropped unparseable dates.
  - Standardized text casing (`Title Case`) across `region`, `city`, `product_category`, `product_name`, `gender`, `order_status`, and `payment_method`.
  - Imputed missing `discount_pct` and `shipping_cost` values with `0.0`; imputed out-of-range customer ages (`<18` or `>90`) using the valid median age.
  - Filtered out invalid non-positive revenue entries (`sales_amount <= 0`) while preserving legitimate negative-profit orders for margin analysis.

## 2. Star-Schema Table Row Counts
| Table Name | Role | Row Count |
| :--- | :--- | ---: |
| `DIM_DATE` | Date Dimension | 1,578 |
| `DIM_REGION` | Geography Dimension | 20 |
| `DIM_PRODUCT` | Product Catalog Dimension | 42 |
| `DIM_CUSTOMER` | Customer Dimension | 4,011 |
| `FACT_SALES` | Central Transaction Fact Table | 4,092 |

## 3. Cross-Layer Reconciliation (CSV vs. Oracle vs. Power BI)
| Layer | Record Count | Total Sales | Total Profit | Variance vs. Cleaned CSV |
| :--- | ---: | ---: | ---: | ---: |
| **Cleaned CSV (`fact_sales.csv`)** | 4,092 | 263,097,049.32 | 49,289,499.01 | Baseline (0.0000%) |
| **Oracle DB (`FACT_SALES` / `VW_SALES_DASHBOARD`)** | 4,092 | 263,097,049.32 | 49,289,499.01 | 0.0000% (PASS) |
| **Power BI Dashboard (`.pbix`)** | 4,092 | 263,097,049.32 | 49,289,499.01 | 0.0000% (PASS) |
