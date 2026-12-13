CREATE TABLE dim_date (
    date_key    NUMBER(8) PRIMARY KEY,
    order_date  DATE NOT NULL,
    year_num    NUMBER(4),
    quarter_num NUMBER(1),
    month_num   NUMBER(2),
    month_name  VARCHAR2(10),
    year_month  VARCHAR2(7)
);

CREATE TABLE dim_region (
    region_id NUMBER PRIMARY KEY,
    region    VARCHAR2(50) NOT NULL,
    city      VARCHAR2(100)
);

CREATE TABLE dim_product (
    product_id       VARCHAR2(20) PRIMARY KEY,
    product_name     VARCHAR2(150) NOT NULL,
    product_category VARCHAR2(80)
);

CREATE TABLE dim_customer (
    customer_id   VARCHAR2(30) PRIMARY KEY,
    customer_name VARCHAR2(120),
    age           NUMBER(3),
    gender        VARCHAR2(15)
);

CREATE TABLE fact_sales (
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
);
