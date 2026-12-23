# Member 4 – Business Analysis, Order Reconciliation & Management Dashboard

**Role:** Member 4 – Data Analyst  
**Project:** ShopSphere E-Commerce Data Integration Platform (Day 03 Hackathon)  
**Primary Data Source:** Live MySQL 8.0+ database `ShopSphere_Ecommerce_DB` (built by Member 3)

---

## 1. Member 4 Responsibilities

- Connect directly to Member 3's live MySQL database (`ShopSphere_Ecommerce_DB`) using environment variables (zero hardcoded passwords).
- Implement comprehensive, double-count-free SQL queries across Orders, Revenue, Products, Customers, Payments, and Deliveries.
- Build an automated 6-check Order Reconciliation Engine (SQL + Python) preserving all inconsistent business records as reportable exceptions.
- Generate professional Business Intelligence reports, Executive Summary, Team Integration summary, CSV exports, and Matplotlib charts.
- Build interactive Management Dashboards:
  - **Self-contained Interactive HTML Dashboard** (`dashboard/index.html`) — 5 live filters, 6 KPI cards, 6 tabbed views, Canvas/SVG charts, zero external server required.
  - **Executive Excel Management Dashboard** (`dashboard/ShopSphere_Management_Dashboard.xlsx`) — formula-driven KPI cards, 6 native Excel charts, conditional severity formatting, and AutoFilters.
  - *(Note: Power BI Desktop was not installed in this Windows environment; the HTML and Excel dashboards provide working, refreshable local alternatives without falsely claiming a `.pbix` file was built.)*

---

## 2. Database Requirements

- **MySQL Server 8.0+** running locally (`127.0.0.1:3306`) or reachable remotely.
- `ShopSphere_Ecommerce_DB` populated and validated by Member 3:
  - `Customers` (60), `Products` (20), `Orders` (210), `Order_Items` (210), `Payments` (200), `Deliveries` (189)
  - 24 SQL views (`vw_kpi_*`, `vw_sales_*`, `vw_recon_*`, etc.)

---

## 3. Python Installation & Required Dependencies

- **Python 3.10+** (tested on Python 3.11.9 on Windows)

Install dependencies from the repository root:

```powershell
pip install -r src/member4_analytics/requirements.txt
```

Packages: `mysql-connector-python`, `pandas`, `numpy`, `matplotlib`, `xlsxwriter`, `python-dotenv`.

*(Uses `mysql-connector-python` directly to avoid Windows Application Control blocking SQLAlchemy's compiled `_cache_key_cy` DLL.)*

---

## 4. Database Configuration (No Passwords in Git)

Copy `.env.example` to `.env` inside `src/member4_analytics/` and enter your local MySQL credentials:

```powershell
Copy-Item src/member4_analytics/.env.example src/member4_analytics/.env
```

> **Convenience Fallback:** If `src/member4_analytics/.env` does not exist, `database_connection.py` automatically falls back to `src/member3_database/.env` (if present locally). Neither `.env` file is ever committed to Git.

---

## 5. Folder Structure

```text
src/member4_analytics/
├── .env.example
├── .gitignore
├── README.md
├── requirements.txt
├── database_connection.py
├── business_analysis.sql
├── revenue_analysis.sql
├── customer_analysis.sql
├── product_analysis.sql
├── payment_analysis.sql
├── delivery_analysis.sql
├── reconciliation_engine.sql
├── reconciliation_engine.py
├── generate_reports.py
├── dashboard/
│   ├── build_dashboard.py
│   ├── index.html                           # Interactive HTML dashboard (5 filters)
│   └── ShopSphere_Management_Dashboard.xlsx # Executive Excel dashboard (6 native charts)
├── reports/
│   ├── business_intelligence_report.md
│   ├── executive_summary.md
│   ├── reconciliation_report.csv
│   ├── reconciliation_summary.csv
│   ├── reconciliation_summary.json
│   └── csv/                                 # Domain CSV exports
└── screenshots/                             # 8 Matplotlib PNG charts
```

---

## 6. Execution Commands (Windows PowerShell, from Repo Root)

### Test MySQL Connection

```powershell
python src/member4_analytics/database_connection.py
```

### Run Individual SQL Analysis Scripts

```powershell
mysql -u root -p ShopSphere_Ecommerce_DB < src/member4_analytics/business_analysis.sql
mysql -u root -p ShopSphere_Ecommerce_DB < src/member4_analytics/revenue_analysis.sql
mysql -u root -p ShopSphere_Ecommerce_DB < src/member4_analytics/product_analysis.sql
mysql -u root -p ShopSphere_Ecommerce_DB < src/member4_analytics/customer_analysis.sql
mysql -u root -p ShopSphere_Ecommerce_DB < src/member4_analytics/payment_analysis.sql
mysql -u root -p ShopSphere_Ecommerce_DB < src/member4_analytics/delivery_analysis.sql
mysql -u root -p ShopSphere_Ecommerce_DB < src/member4_analytics/reconciliation_engine.sql
```

### Run the Reconciliation Engine

```powershell
python src/member4_analytics/reconciliation_engine.py
```

Outputs `reports/reconciliation_report.csv`, `reports/reconciliation_summary.csv`, and `reports/reconciliation_summary.json`.

### Generate All BI Reports, CSVs & Matplotlib Charts

```powershell
python src/member4_analytics/generate_reports.py
```

Outputs `reports/business_intelligence_report.md`, `reports/executive_summary.md`, `reports/csv/*.csv`, and `screenshots/*.png`.

### Build / Refresh Both Management Dashboards

```powershell
python src/member4_analytics/dashboard/build_dashboard.py
```

Open `src/member4_analytics/dashboard/index.html` in any browser (works offline!) or `ShopSphere_Management_Dashboard.xlsx` in Microsoft Excel.

---

## 7. Dashboard Filters & Features

- **5 Interactive Filters (`index.html`):** Date Range (From/To + `Include Missing Dates`), Source System (`Website`/`Mobile`), City, Product Category, Order Status + `Reset Filters`.
- **6 Dynamic Executive KPI Cards:** Total Orders, Gross Valid Order Value, Successful Payments, Total Customers, Total Products, Reconciliation Issues.
- **6 Interactive Tabs:** Sales Performance, Product Performance, Customer Performance, Payments & Delivery, Reconciliation Engine, Order Explorer.
- **Excel Dashboard (`ShopSphere_Management_Dashboard.xlsx`):** Formula-driven KPI cards, 6 native Excel charts, color-coded severity cells, and AutoFilters on `Order_Data`, `Reconciliation`, `Products`, `Payments`, and `Deliveries`.

---

## 8. Troubleshooting

| Issue | Resolution |
|---|---|
| `Access denied for user 'root'@'localhost'` | Check `MYSQL_PASSWORD` in `src/member4_analytics/.env` (or `src/member3_database/.env`). |
| `Unknown database 'ShopSphere_Ecommerce_DB'` | Run Member 3's `create_database.py` and `load_data.py` first. |
| Missing `order_date` bucket in charts | Expected due to upstream Member 2 mixed-date parsing; preserved transparently as `'Unknown (Missing Date)'`. |
| `SQLAlchemy` DLL blocked on Windows | Not used by Member 4 — all scripts connect directly via `mysql-connector-python`. |

---

## 9. Output Files Summary

- **SQL Scripts (7):** `business_analysis.sql`, `revenue_analysis.sql`, `product_analysis.sql`, `customer_analysis.sql`, `payment_analysis.sql`, `delivery_analysis.sql`, `reconciliation_engine.sql`
- **Python Pipelines (4):** `database_connection.py`, `reconciliation_engine.py`, `generate_reports.py`, `dashboard/build_dashboard.py`
- **Reports:** `business_intelligence_report.md`, `executive_summary.md`, `reconciliation_report.csv`, `reconciliation_summary.csv`, `reconciliation_summary.json`, plus 26 CSVs in `reports/csv/`
- **Charts:** 8 PNG charts in `screenshots/`
- **Dashboards:** `dashboard/index.html` and `dashboard/ShopSphere_Management_Dashboard.xlsx`
