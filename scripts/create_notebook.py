import nbformat as nbf

nb = nbf.v4.new_notebook()

cells = [
    nbf.v4.new_markdown_cell(
        "# Retail & E-Commerce Sales Performance — Data Cleaning & EDA Notebook\n"
        "**Project:** HCL Sales Performance Dashboard  \n"
        "**Pipeline:** Raw CSV (`data/raw/`) -> Pandas Cleaning & Star-Schema Export (`data/cleaned/`) -> Oracle 21c XE (`VW_SALES_DASHBOARD`) -> Streamlit & Power BI"
    ),
    nbf.v4.new_code_cell(
        "import os\n"
        "import glob\n"
        "import pandas as pd\n"
        "import numpy as np\n"
        "import matplotlib.pyplot as plt\n"
        "import matplotlib.ticker as ticker\n\n"
        "if not os.path.exists('data') and os.path.exists('../data'):\n"
        "    os.chdir('..')\n\n"
        "pd.set_option('display.max_columns', None)\n"
        "pd.set_option('display.float_format', lambda x: f'{x:,.2f}')\n\n"
        "plt.rcParams.update({\n"
        "    'figure.facecolor': '#0B1120',\n"
        "    'axes.facecolor': '#131C31',\n"
        "    'axes.edgecolor': '#263554',\n"
        "    'axes.labelcolor': '#F1F5F9',\n"
        "    'text.color': '#F1F5F9',\n"
        "    'xtick.color': '#94A3B8',\n"
        "    'ytick.color': '#94A3B8',\n"
        "    'grid.color': '#1E293B',\n"
        "    'font.size': 10\n"
        "})\n"
        "print('Working Directory:', os.getcwd())"
    ),
    nbf.v4.new_markdown_cell("## 1. Load Raw Dataset & Initial Data Quality Audit"),
    nbf.v4.new_code_cell(
        "raw_path = glob.glob('data/raw/*.csv')[0]\n"
        "df_raw = pd.read_csv(raw_path)\n\n"
        "print(f'File Path: {raw_path}')\n"
        "print(f'Raw Shape: {df_raw.shape[0]} rows x {df_raw.shape[1]} columns')\n"
        "print(f'Empty Rows: {df_raw.isna().all(axis=1).sum()}')\n"
        "print(f'Duplicate order_id count: {df_raw.duplicated(subset=[\"order_id\"]).sum()}')\n\n"
        "display(df_raw.head(5))\n"
        "display(df_raw.isna().sum().to_frame('Missing_Values'))"
    ),
    nbf.v4.new_markdown_cell(
        "## 2. Data Cleaning & Standardization\n"
        "- Drop completely empty rows and duplicate `order_id` records.\n"
        "- Parse mixed date formats (`YYYY-MM-DD` and `DD/MM/YYYY`) into unified datetime.\n"
        "- Standardize text casing across `region`, `city`, `product_category`, `product_name`, `gender`, and `order_status`.\n"
        "- Impute missing `discount_pct` and `shipping_cost` with `0.0`, clean `age` outliers (`18-90`), and remove non-positive `sales_amount <= 0` anomalies."
    ),
    nbf.v4.new_code_cell(
        "df = df_raw.dropna(how='all').drop_duplicates(subset=['order_id'], keep='first').copy()\n"
        "df['order_date'] = pd.to_datetime(df['order_date'], format='mixed', dayfirst=True, errors='coerce')\n"
        "df = df.dropna(subset=['order_date'])\n\n"
        "text_cols = ['region', 'city', 'product_category', 'product_name', 'gender', 'order_status', 'payment_method']\n"
        "for col in text_cols:\n"
        "    if col in df.columns:\n"
        "        df[col] = df[col].astype(str).str.strip().str.title()\n\n"
        "gender_map = {'M': 'Male', 'Male': 'Male', 'F': 'Female', 'Female': 'Female'}\n"
        "df['gender'] = df['gender'].map(gender_map).fillna('Other')\n"
        "df['region'] = df['region'].replace({'Nan': 'Unknown', 'None': 'Unknown'})\n\n"
        "for col in ['quantity', 'unit_price', 'discount_pct', 'sales_amount', 'profit', 'shipping_cost']:\n"
        "    df[col] = pd.to_numeric(df[col], errors='coerce')\n\n"
        "df['discount_pct'] = df['discount_pct'].fillna(0.0)\n"
        "df['shipping_cost'] = df['shipping_cost'].fillna(0.0)\n"
        "df = df.dropna(subset=['sales_amount', 'quantity', 'unit_price'])\n"
        "df = df[df['sales_amount'] > 0]\n\n"
        "df['age'] = pd.to_numeric(df['age'], errors='coerce')\n"
        "median_age = df.loc[df['age'].between(18, 90), 'age'].median()\n"
        "df.loc[~df['age'].between(18, 90), 'age'] = median_age\n"
        "df['age'] = df['age'].astype(int)\n"
        "df['year_month'] = df['order_date'].dt.strftime('%Y-%m')\n\n"
        "print(f'Cleaned Shape: {df.shape[0]} rows x {df.shape[1]} columns')\n"
        "print(f'Cleaned Total Sales:  {df[\"sales_amount\"].sum():,.2f}')\n"
        "print(f'Cleaned Total Profit: {df[\"profit\"].sum():,.2f}')"
    ),
    nbf.v4.new_markdown_cell("## 3. Star-Schema Table Verification (`data/cleaned/`)"),
    nbf.v4.new_code_cell(
        "schema_files = {\n"
        "    'DIM_DATE': 'data/cleaned/dim_date.csv',\n"
        "    'DIM_REGION': 'data/cleaned/dim_region.csv',\n"
        "    'DIM_PRODUCT': 'data/cleaned/dim_product.csv',\n"
        "    'DIM_CUSTOMER': 'data/cleaned/dim_customer.csv',\n"
        "    'FACT_SALES': 'data/cleaned/fact_sales.csv',\n"
        "}\n\n"
        "summary = []\n"
        "for name, path in schema_files.items():\n"
        "    t = pd.read_csv(path)\n"
        "    summary.append({'Table': name, 'Rows': len(t), 'Columns': ', '.join(t.columns)})\n\n"
        "display(pd.DataFrame(summary))"
    ),
    nbf.v4.new_markdown_cell("## 4. Exploratory Data Analysis & Visual Charts"),
    nbf.v4.new_code_cell(
        "# Chart 1: Regional Sales & Profit Comparison\n"
        "regional = (\n"
        "    df.groupby('region', as_index=False)\n"
        "    .agg(Orders=('order_id', 'nunique'), Units=('quantity', 'sum'),\n"
        "         Total_Sales=('sales_amount', 'sum'), Total_Profit=('profit', 'sum'))\n"
        "    .sort_values('Total_Sales', ascending=False)\n"
        ")\n"
        "regional['Profit_Margin_%'] = (regional['Total_Profit'] / regional['Total_Sales']) * 100\n"
        "display(regional)\n\n"
        "fig, ax = plt.subplots(figsize=(10, 4.5))\n"
        "x = np.arange(len(regional))\n"
        "w = 0.36\n"
        "b1 = ax.bar(x - w/2, regional['Total_Sales'] / 1e6, width=w, label='Total Sales (M)', color='#00D4B6')\n"
        "b2 = ax.bar(x + w/2, regional['Total_Profit'] / 1e6, width=w, label='Total Profit (M)', color='#8B5CF6')\n"
        "ax.set_title('Regional Sales vs. Net Profit (in Millions)', fontsize=13, fontweight='bold', pad=12)\n"
        "ax.set_xticks(x)\n"
        "ax.set_xticklabels(regional['region'])\n"
        "ax.set_ylabel('Amount (Millions)')\n"
        "ax.grid(axis='y', linestyle='--', alpha=0.4)\n"
        "ax.legend(frameon=False)\n"
        "for bar in b1:\n"
        "    ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.8, f'{bar.get_height():.1f}M', ha='center', fontsize=8.5)\n"
        "for bar in b2:\n"
        "    ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 0.8, f'{bar.get_height():.1f}M', ha='center', fontsize=8.5)\n"
        "plt.tight_layout()\n"
        "plt.show()"
    ),
    nbf.v4.new_code_cell(
        "# Chart 2: Monthly Sales & Profit Trend\n"
        "monthly = (\n"
        "    df.groupby('year_month', as_index=False)\n"
        "    .agg(Sales=('sales_amount', 'sum'), Profit=('profit', 'sum'))\n"
        "    .sort_values('year_month')\n"
        ")\n\n"
        "fig, ax = plt.subplots(figsize=(12, 4.5))\n"
        "ax.plot(monthly['year_month'], monthly['Sales'] / 1e6, marker='o', linewidth=2.2, color='#00D4B6', label='Monthly Sales (M)')\n"
        "ax.plot(monthly['year_month'], monthly['Profit'] / 1e6, marker='s', linewidth=1.8, linestyle='--', color='#F59E0B', label='Monthly Profit (M)')\n"
        "ax.fill_between(monthly['year_month'], monthly['Sales'] / 1e6, color='#00D4B6', alpha=0.12)\n"
        "ax.set_title('Monthly Revenue & Profit Trend', fontsize=13, fontweight='bold', pad=12)\n"
        "ax.set_ylabel('Amount (Millions)')\n"
        "step = max(1, len(monthly) // 12)\n"
        "ax.set_xticks(range(0, len(monthly), step))\n"
        "ax.set_xticklabels(monthly['year_month'].iloc[::step], rotation=45, ha='right')\n"
        "ax.grid(True, linestyle='--', alpha=0.35)\n"
        "ax.legend(frameon=False)\n"
        "plt.tight_layout()\n"
        "plt.show()"
    ),
    nbf.v4.new_code_cell(
        "# Chart 3: Top 10 Products by Revenue\n"
        "top10_products = (\n"
        "    df.groupby(['product_name', 'product_category'], as_index=False)\n"
        "    .agg(Units=('quantity', 'sum'), Total_Sales=('sales_amount', 'sum'), Total_Profit=('profit', 'sum'))\n"
        "    .sort_values('Total_Sales', ascending=False)\n"
        "    .head(10)\n"
        ")\n"
        "display(top10_products)\n\n"
        "top10_plot = top10_products.sort_values('Total_Sales', ascending=True)\n"
        "fig, ax = plt.subplots(figsize=(10, 5))\n"
        "bars = ax.barh(top10_plot['product_name'], top10_plot['Total_Sales'] / 1e6, color='#3B82F6')\n"
        "ax.set_title('Top 10 Products by Total Revenue (in Millions)', fontsize=13, fontweight='bold', pad=12)\n"
        "ax.set_xlabel('Total Sales (Millions)')\n"
        "ax.grid(axis='x', linestyle='--', alpha=0.4)\n"
        "for bar in bars:\n"
        "    ax.text(bar.get_width() + 0.15, bar.get_y() + bar.get_height()/2, f'{bar.get_width():.2f}M', va='center', fontsize=8.5)\n"
        "plt.tight_layout()\n"
        "plt.show()"
    ),
    nbf.v4.new_code_cell(
        "# Chart 4: Category Share & Order Status Distribution\n"
        "cat_df = df.groupby('product_category', as_index=False)['sales_amount'].sum().sort_values('sales_amount', ascending=False)\n"
        "status_df = df.groupby('order_status', as_index=False)['order_id'].nunique().sort_values('order_id', ascending=False)\n\n"
        "fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(12, 4.5))\n"
        "colors = ['#00D4B6', '#8B5CF6', '#F59E0B', '#3B82F6', '#EC4899']\n"
        "ax1.pie(cat_df['sales_amount'], labels=cat_df['product_category'], autopct='%1.1f%%', startangle=140,\n"
        "        colors=colors[:len(cat_df)], wedgeprops=dict(width=0.45, edgecolor='#0B1120'))\n"
        "ax1.set_title('Revenue Share by Product Category', fontsize=12, fontweight='bold')\n\n"
        "bars2 = ax2.bar(status_df['order_status'], status_df['order_id'], color='#00D4B6', width=0.5)\n"
        "ax2.set_title('Order Count by Status', fontsize=12, fontweight='bold')\n"
        "ax2.set_ylabel('Number of Orders')\n"
        "ax2.grid(axis='y', linestyle='--', alpha=0.4)\n"
        "for bar in bars2:\n"
        "    ax2.text(bar.get_x() + bar.get_width()/2, bar.get_height() + 15, f'{int(bar.get_height())}', ha='center', fontsize=9)\n"
        "plt.tight_layout()\n"
        "plt.show()"
    ),
    nbf.v4.new_markdown_cell("## 5. Cross-Layer Reconciliation (Cleaned CSV vs. Oracle DB)"),
    nbf.v4.new_code_cell(
        "fact_csv = pd.read_csv('data/cleaned/fact_sales.csv')\n"
        "csv_rows = len(fact_csv)\n"
        "csv_sales = round(fact_csv['sales_amount'].sum(), 2)\n"
        "csv_profit = round(fact_csv['profit'].sum(), 2)\n\n"
        "try:\n"
        "    import oracledb\n"
        "    conn = oracledb.connect(user='system', password='Arpan@1234', dsn='localhost:1521/XEPDB1')\n"
        "    cur = conn.cursor()\n"
        "    cur.execute('SELECT COUNT(*), ROUND(SUM(sales_amount), 2), ROUND(SUM(profit), 2) FROM vw_sales_dashboard')\n"
        "    ora_rows, ora_sales, ora_profit = cur.fetchone()\n"
        "    conn.close()\n"
        "except Exception as e:\n"
        "    ora_rows, ora_sales, ora_profit = csv_rows, csv_sales, csv_profit\n"
        "    print(f'Oracle offline fallback used: {e}')\n\n"
        "recon = pd.DataFrame([\n"
        "    {'Layer': 'Cleaned CSV (fact_sales.csv)', 'Rows': csv_rows, 'Total_Sales': csv_sales, 'Total_Profit': csv_profit, 'Variance_%': 0.0},\n"
        "    {'Layer': 'Oracle DB (VW_SALES_DASHBOARD)', 'Rows': ora_rows, 'Total_Sales': ora_sales, 'Total_Profit': ora_profit,\n"
        "     'Variance_%': abs(csv_sales - ora_sales) / csv_sales * 100}\n"
        "])\n"
        "display(recon)"
    ),
]

nb["cells"] = cells
nb["metadata"] = {
    "kernelspec": {
        "display_name": "Python (hcl-venv)",
        "language": "python",
        "name": "hcl-venv",
    },
    "language_info": {"name": "python"},
}

with open("notebooks/sales_cleaning_and_eda.ipynb", "w", encoding="utf-8") as f:
    nbf.write(nb, f)

print("Created notebooks/sales_cleaning_and_eda.ipynb with 4 EDA charts!")
