import pandas as pd
import oracledb

DB_USER = "system"
DB_PASS = "Arpan@1234"
DB_DSN  = "localhost:1521/XEPDB1"

conn = oracledb.connect(user=DB_USER, password=DB_PASS, dsn=DB_DSN)
cursor = conn.cursor()

# 1. Drop existing tables in FK-safe order
for tbl in ["fact_sales", "dim_date", "dim_region", "dim_product", "dim_customer"]:
    try:
        cursor.execute(f"DROP TABLE {tbl} CASCADE CONSTRAINTS")
    except oracledb.DatabaseError:
        pass

# 2. Create Star-Schema tables
ddl_statements = [
    """CREATE TABLE dim_date (
        date_key    NUMBER(8) PRIMARY KEY,
        order_date  DATE NOT NULL,
        year_num    NUMBER(4),
        quarter_num NUMBER(1),
        month_num   NUMBER(2),
        month_name  VARCHAR2(10),
        year_month  VARCHAR2(7)
    )""",
    """CREATE TABLE dim_region (
        region_id NUMBER PRIMARY KEY,
        region    VARCHAR2(50) NOT NULL,
        city      VARCHAR2(100)
    )""",
    """CREATE TABLE dim_product (
        product_id       VARCHAR2(20) PRIMARY KEY,
        product_name     VARCHAR2(150) NOT NULL,
        product_category VARCHAR2(80)
    )""",
    """CREATE TABLE dim_customer (
        customer_id   VARCHAR2(30) PRIMARY KEY,
        customer_name VARCHAR2(120),
        age           NUMBER(3),
        gender        VARCHAR2(15)
    )""",
    """CREATE TABLE fact_sales (
        order_id       VARCHAR2(30) PRIMARY KEY,
        date_key       NUMBER(8) REFERENCES dim_date(date_key),
        customer_id    VARCHAR2(30) REFERENCES dim_customer(customer_id),
        product_id     VARCHAR2(20) REFERENCES dim_product(product_id),
        region_id      NUMBER REFERENCES dim_region(region_id),
        quantity       NUMBER(10),
        unit_price     NUMBER(12, 2),
        discount_pct   NUMBER(5, 4),
        sales_amount   NUMBER(14, 2),
        profit         NUMBER(14, 2),
        shipping_cost  NUMBER(10, 2),
        payment_method VARCHAR2(40),
        order_status   VARCHAR2(30),
        return_flag    VARCHAR2(10)
    )"""
]

for stmt in ddl_statements:
    cursor.execute(stmt)
print("Created all 5 Star-Schema tables.")

# 3. Load cleaned CSVs in dependency order
tables = [
    ("dim_date", "data/cleaned/dim_date.csv"),
    ("dim_region", "data/cleaned/dim_region.csv"),
    ("dim_product", "data/cleaned/dim_product.csv"),
    ("dim_customer", "data/cleaned/dim_customer.csv"),
    ("fact_sales", "data/cleaned/fact_sales.csv"),
]

for table_name, path in tables:
    df = pd.read_csv(path)
    if "order_date" in df.columns:
        df["order_date"] = pd.to_datetime(df["order_date"])
    df = df.astype(object).where(pd.notnull(df), None)

    cols = ", ".join(df.columns)
    binds = ", ".join([f":{i+1}" for i in range(len(df.columns))])
    sql = f"INSERT INTO {table_name} ({cols}) VALUES ({binds})"

    cursor.executemany(sql, df.values.tolist())
    conn.commit()
    print(f"Loaded {len(df)} rows into {table_name.upper()}")

# 4. Create Power BI reporting view
cursor.execute("""
CREATE OR REPLACE VIEW vw_sales_dashboard AS
SELECT 
    f.order_id, d.order_date, d.year_num, d.quarter_num, d.month_num,
    d.month_name, d.year_month, r.region, r.city, p.product_category,
    p.product_name, c.customer_id, c.customer_name, c.age, c.gender,
    f.quantity, f.unit_price, f.discount_pct, f.sales_amount,
    f.profit, f.shipping_cost, f.payment_method, f.order_status, f.return_flag
FROM fact_sales f
JOIN dim_date d     ON f.date_key = d.date_key
JOIN dim_region r   ON f.region_id = r.region_id
JOIN dim_product p  ON f.product_id = p.product_id
JOIN dim_customer c ON f.customer_id = c.customer_id
""")
print("Created view VW_SALES_DASHBOARD.")

# 5. Print Oracle Reconciliation & Regional Summary
cursor.execute("SELECT COUNT(*), ROUND(SUM(sales_amount), 2), ROUND(SUM(profit), 2) FROM fact_sales")
row_cnt, total_sales, total_profit = cursor.fetchone()
print("\n--- ORACLE RECONCILIATION ---")
print(f"Oracle Row Count:    {row_cnt}")
print(f"Oracle Total Sales:  {total_sales:,.2f}")
print(f"Oracle Total Profit: {total_profit:,.2f}")

print("\n--- REGIONAL PERFORMANCE ---")
cursor.execute("""
SELECT r.region, COUNT(f.order_id), ROUND(SUM(f.sales_amount), 2), ROUND(SUM(f.profit), 2)
FROM fact_sales f JOIN dim_region r ON f.region_id = r.region_id
GROUP BY r.region ORDER BY 3 DESC
""")
for row in cursor.fetchall():
    print(f"Region: {row[0]:<10} | Orders: {row[1]:<5} | Sales: {row[2]:>12,.2f} | Profit: {row[3]:>10,.2f}")

cursor.close()
conn.close()
