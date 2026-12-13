-- 1. Cross-Layer Reconciliation Query
SELECT 
    COUNT(*) AS oracle_row_count,
    ROUND(SUM(sales_amount), 2) AS oracle_total_sales,
    ROUND(SUM(profit), 2) AS oracle_total_profit
FROM fact_sales;

-- 2. Regional Sales & Profit Summary (JOIN + GROUP BY)
SELECT 
    r.region,
    COUNT(f.order_id) AS total_orders,
    SUM(f.quantity) AS total_units,
    ROUND(SUM(f.sales_amount), 2) AS total_sales,
    ROUND(SUM(f.profit), 2) AS total_profit,
    ROUND(SUM(f.profit) / NULLIF(SUM(f.sales_amount), 0) * 100, 2) AS profit_margin_pct
FROM fact_sales f
JOIN dim_region r ON f.region_id = r.region_id
GROUP BY r.region
ORDER BY total_sales DESC;

-- 3. Top 10 Products by Revenue (Window Function: RANK)
SELECT * FROM (
    SELECT 
        p.product_name,
        p.product_category,
        SUM(f.quantity) AS total_units,
        ROUND(SUM(f.sales_amount), 2) AS total_sales,
        RANK() OVER (ORDER BY SUM(f.sales_amount) DESC) AS sales_rank
    FROM fact_sales f
    JOIN dim_product p ON f.product_id = p.product_id
    GROUP BY p.product_name, p.product_category
)
WHERE sales_rank <= 10;

-- 4. Monthly Sales Trend, YTD Running Total & MoM Growth (Window Functions)
SELECT 
    d.year_num,
    d.month_num,
    d.year_month,
    ROUND(SUM(f.sales_amount), 2) AS monthly_sales,
    ROUND(SUM(SUM(f.sales_amount)) OVER (
        PARTITION BY d.year_num ORDER BY d.month_num
    ), 2) AS ytd_running_sales,
    ROUND(
        (SUM(f.sales_amount) - LAG(SUM(f.sales_amount)) OVER (ORDER BY d.year_num, d.month_num))
        / NULLIF(LAG(SUM(f.sales_amount)) OVER (ORDER BY d.year_num, d.month_num), 0) * 100, 
    2) AS mom_growth_pct
FROM fact_sales f
JOIN dim_date d ON f.date_key = d.date_key
GROUP BY d.year_num, d.month_num, d.year_month
ORDER BY d.year_num, d.month_num;

-- 5. Power BI Reporting View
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
JOIN dim_customer c ON f.customer_id = c.customer_id;
