import glob
import os
import pandas as pd
import numpy as np

# 1. Locate raw CSV automatically
raw_files = glob.glob("data/raw/*.csv")
if not raw_files:
    raise FileNotFoundError("No CSV found in data/raw/. Place the Kaggle CSV there first.")

raw_path = raw_files[0]
df_raw = pd.read_csv(raw_path)

raw_row_count = len(df_raw)
raw_total_sales = pd.to_numeric(df_raw["sales_amount"], errors="coerce").sum()

print(f"Loaded: {raw_path}")
print(f"Raw Rows: {raw_row_count} | Raw Total Sales: {raw_total_sales:,.2f}")

df = df_raw.copy()

# 2. Drop completely empty rows & duplicate order_ids
empty_rows = df.isna().all(axis=1).sum()
df = df.dropna(how="all")

dup_rows = df.duplicated(subset=["order_id"]).sum()
df = df.drop_duplicates(subset=["order_id"], keep="first")

# 3. Fix mixed date formats (YYYY-MM-DD and DD/MM/YYYY)
df["order_date"] = pd.to_datetime(df["order_date"], format="mixed", dayfirst=True, errors="coerce")
invalid_dates = df["order_date"].isna().sum()
df = df.dropna(subset=["order_date"])

# 4. Standardize categorical strings (Region, Gender, Status, Category)
text_cols = ["region", "city", "product_category", "product_name", "gender", "order_status", "payment_method"]
for col in text_cols:
    if col in df.columns:
        df[col] = df[col].astype(str).str.strip().str.title()

gender_map = {"M": "Male", "Male": "Male", "F": "Female", "Female": "Female"}
df["gender"] = df["gender"].map(gender_map).fillna("Other")
df["region"] = df["region"].replace({"Nan": "Unknown", "None": "Unknown"})

# 5. Handle numeric nulls & negative amount edge cases
num_cols = ["quantity", "unit_price", "discount_pct", "sales_amount", "profit", "shipping_cost"]
for col in num_cols:
    df[col] = pd.to_numeric(df[col], errors="coerce")

# Impute missing discount/shipping with 0; drop rows missing core sales_amount or quantity
df["discount_pct"] = df["discount_pct"].fillna(0.0)
df["shipping_cost"] = df["shipping_cost"].fillna(0.0)
df = df.dropna(subset=["sales_amount", "quantity", "unit_price"])

# Flag negative sales/quantities (anomalies) vs valid negative profit (loss-making orders)
neg_sales_count = (df["sales_amount"] <= 0).sum()
df = df[df["sales_amount"] > 0]  # Remove invalid non-positive revenue rows

# Clean customer age outliers (keep realistic 18-90 range, impute others with median)
df["age"] = pd.to_numeric(df["age"], errors="coerce")
median_age = df.loc[df["age"].between(18, 90), "age"].median()
df.loc[~df["age"].between(18, 90), "age"] = median_age
df["age"] = df["age"].astype(int)

# 6. Export Star Schema tables for Oracle & Power BI
os.makedirs("data/cleaned", exist_ok=True)

# Dimension: Date
dim_date = pd.DataFrame({"order_date": df["order_date"].drop_duplicates().sort_values()})
dim_date["date_key"] = dim_date["order_date"].dt.strftime("%Y%m%d").astype(int)
dim_date["year_num"] = dim_date["order_date"].dt.year
dim_date["quarter_num"] = dim_date["order_date"].dt.quarter
dim_date["month_num"] = dim_date["order_date"].dt.month
dim_date["month_name"] = dim_date["order_date"].dt.strftime("%b")
dim_date["year_month"] = dim_date["order_date"].dt.strftime("%Y-%m")
dim_date["order_date"] = dim_date["order_date"].dt.strftime("%Y-%m-%d")
dim_date.to_csv("data/cleaned/dim_date.csv", index=False)

# Dimension: Region
dim_region = df[["region", "city"]].drop_duplicates().reset_index(drop=True)
dim_region["region_id"] = dim_region.index + 1
dim_region = dim_region[["region_id", "region", "city"]]
dim_region.to_csv("data/cleaned/dim_region.csv", index=False)

# Dimension: Product
dim_product = df[["product_name", "product_category"]].drop_duplicates().reset_index(drop=True)
dim_product["product_id"] = ["PROD-" + str(i + 1).zfill(4) for i in dim_product.index]
dim_product = dim_product[["product_id", "product_name", "product_category"]]
dim_product.to_csv("data/cleaned/dim_product.csv", index=False)

# Dimension: Customer
dim_customer = df[["customer_id", "customer_name", "age", "gender"]].drop_duplicates(subset=["customer_id"]).reset_index(drop=True)
dim_customer.to_csv("data/cleaned/dim_customer.csv", index=False)

# Fact: Sales
fact_sales = df.merge(dim_region, on=["region", "city"], how="left") \
               .merge(dim_product, on=["product_name", "product_category"], how="left")
fact_sales["date_key"] = fact_sales["order_date"].dt.strftime("%Y%m%d").astype(int)

fact_cols = [
    "order_id", "date_key", "customer_id", "product_id", "region_id",
    "quantity", "unit_price", "discount_pct", "sales_amount",
    "profit", "shipping_cost", "payment_method", "order_status", "return_flag"
]
fact_sales = fact_sales[fact_cols]
fact_sales.to_csv("data/cleaned/fact_sales.csv", index=False)

# Master flat file for easy reconciliation
df["order_date"] = df["order_date"].dt.strftime("%Y-%m-%d")
df.to_csv("data/cleaned/cleaned_retail_sales.csv", index=False)

# 7. Reconciliation Summary
clean_row_count = len(fact_sales)
clean_total_sales = fact_sales["sales_amount"].sum()
variance_pct = abs(raw_total_sales - clean_total_sales) / raw_total_sales * 100

print("\n--- DATA QUALITY & RECONCILIATION SUMMARY ---")
print(f"Empty Rows Dropped:      {empty_rows}")
print(f"Duplicate Orders Dropped:{dup_rows}")
print(f"Invalid Dates Dropped:   {invalid_dates}")
print(f"Non-Positive Sales Fixed:{neg_sales_count}")
print(f"Cleaned Rows:            {clean_row_count}")
print(f"Cleaned Total Sales:     {clean_total_sales:,.2f}")
print(f"Sales Variance (%):      {variance_pct:.4f}%")