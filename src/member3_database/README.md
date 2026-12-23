# Member 3 – MySQL Database Engineering (`ShopSphere_Ecommerce_DB`)

**Prepared by:** Lokeshwar (Member 3 – Database Engineer)  
**Project:** ShopSphere E-Commerce Data Integration Hackathon  
**Target Engine:** MySQL 8.0+ (InnoDB, `utf8mb4` / `utf8mb4_0900_ai_ci`)  
**Database Name:** `ShopSphere_Ecommerce_DB`

---

## 1. Member 3 Responsibilities

- Inspect Member 1's integration outputs and Member 2's actual cleaned CSV datasets in `data/cleaned/`.
- Design and build the normalized relational MySQL 8.0+ schema (`ShopSphere_Ecommerce_DB`) with six tables, primary keys, unique constraints, foreign keys, and non-duplicate indexes.
- Build an idempotent, transactional Python CSV-to-MySQL loader respecting dependency order and preserving real source anomalies transparently (never silently discarding invalid rows or inserting fake records).
- Validate record counts, primary keys, foreign keys, missing/anomalous values, orphan payments/deliveries, and order-vs-payment mismatches.
- Provide 17 reusable business analysis views (free of double-counting) and 6 reconciliation views (+ executive summary view) for Member 4 (Jabi – Data Analyst).
- Document schema, setup, execution, validation findings, and handover instructions.

---

## 2. Database Architecture & Table Structure

All tables use `ENGINE=InnoDB` and `utf8mb4` collation. Data is loaded exclusively from Member 2's actual cleaned files in `data/cleaned/`.

| Table | Source CSV (`data/cleaned/`) | Primary Key | Key Design Notes |
|---|---|---|---|
| `Customers` | `customer_master.csv` | `customer_id` | `email` & `mobile_number` intentionally non-UNIQUE to preserve duplicate customer profiles (`CUST056`–`CUST060`). |
| `Products` | `product_master.csv` | `product_id` | Master product catalog with price & inventory stock. |
| `Orders` | `unified_orders.csv` | `order_id` | Deduplicated on `source_order_id` (`UNIQUE`). Nullable `customer_id` FK preserves orders with missing customer references. |
| `Order_Items` | `unified_orders.csv` | `order_item_id` | No separate order-items CSV exists in `data/cleaned/`. `UNIQUE (order_id, line_number)` prevents duplicates while supporting multi-item orders. Generated `STORED` column `line_amount = quantity * unit_price`. Nullable `product_id` FK preserves `PROD999` / `ITEM999` via `source_product_code`. |
| `Payments` | `payment_transactions.csv` | `payment_id` | Supports 1:N payments per order (no UNIQUE on `order_id`). Nullable `order_id` FK preserves orphan payments (`WEB9991`–`WEB9994`) with `order_reference` intact. |
| `Deliveries` | `delivery_information.csv` | `delivery_id` | Supports 1:N deliveries per order (no UNIQUE on `order_id`). Nullable `order_id` FK supports orphan preservation if encountered. |

### Entity Relationships

```text
Customers  (1) ──< (N) Orders       [Orders.customer_id -> Customers.customer_id, ON DELETE SET NULL]
Orders     (1) ──< (N) Order_Items  [Order_Items.order_id -> Orders.order_id, ON DELETE CASCADE]
Products   (1) ──< (N) Order_Items  [Order_Items.product_id -> Products.product_id, ON DELETE SET NULL]
Orders     (1) ──< (N) Payments     [Payments.order_id -> Orders.order_id, ON DELETE SET NULL]
Orders     (1) ──< (N) Deliveries   [Deliveries.order_id -> Orders.order_id, ON DELETE SET NULL]
```

---

## 3. Folder Structure

```text
src/member3_database/
├── .env.example                 # Environment variable template (NO real passwords)
├── .gitignore                   # Protects local .env and Python cache files
├── README.md                    # Complete Member 3 documentation
├── requirements.txt             # Python dependencies
├── schema.sql                   # Consolidated database + 6 tables + explicit indexes DDL
├── create_tables.sql            # Database & 6-table DDL
├── indexes.sql                  # Idempotent index creation (skips duplicate PK/UNIQUE/FK indexes)
├── business_views.sql           # 17 business views + 6 reconciliation views + summary view
├── reconciliation_queries.sql   # Standalone reconciliation & audit SQL queries for Member 4
├── database_validation.sql      # 14 SQL validation checks
├── database_connection.py       # Env-driven MySQL connector + SQLAlchemy engine + SQL runner
├── create_database.py           # Creates DB, tables, indexes, and views
├── load_data.py                 # Idempotent CSV-to-MySQL loader in dependency order
├── validation.py                # Runs live validation & writes database_validation_report.md
└── reports/
    ├── database_validation_report.md
    └── member4_handover.md
```

---

## 4. Required Software & Dependencies

- **MySQL Server 8.0+** (running locally or accessible remotely)
- **Python 3.10+**
- Optional GUI clients: MySQL Workbench, DBeaver, or Power BI Desktop

Install Python dependencies from the repository root:

```bash
pip install -r src/member3_database/requirements.txt
```

Packages in `requirements.txt`: `mysql-connector-python`, `SQLAlchemy`, `pandas`, `python-dotenv`.

> **Windows Compatibility Note:** `database_connection.py` lazy-imports `SQLAlchemy` only inside `get_sqlalchemy_engine()`, so `create_database.py`, `load_data.py`, and `validation.py` run cleanly via `mysql-connector-python` even on Windows machines where Application Control blocks SQLAlchemy's compiled `_cache_key_cy` DLL.

---

## 5. Environment Variable Configuration

Copy `.env.example` to `.env` inside `src/member3_database/` and fill in your local MySQL credentials:

```powershell
Copy-Item src/member3_database/.env.example src/member3_database/.env
```

Variables:

```env
MYSQL_HOST=127.0.0.1
MYSQL_PORT=3306
MYSQL_USER=root
MYSQL_PASSWORD=your_mysql_password_here
MYSQL_DATABASE=ShopSphere_Ecommerce_DB
```

> **Security Note:** Never commit `.env` or hardcode actual passwords in any Python or SQL file. `src/member3_database/.gitignore` ignores `.env` automatically.

---

## 6. Execution Commands (Run from Repository Root)

### Step 1: Test MySQL connection

```bash
python src/member3_database/database_connection.py
```

### Step 2: Create database, tables, indexes, and SQL views

```bash
python src/member3_database/create_database.py
```

*(Alternatively, run `src/member3_database/schema.sql` followed by `src/member3_database/business_views.sql` in MySQL Workbench or the `mysql` CLI.)*

### Step 3: Load Member 2's cleaned CSV datasets (repeatable / idempotent)

```bash
python src/member3_database/load_data.py
```

Dependency import order: `Customers` → `Products` → `Orders` → `Order_Items` → `Payments` → `Deliveries`.  
Re-running `load_data.py` uses `INSERT ... ON DUPLICATE KEY UPDATE` and inserts **zero** duplicates. Rejected duplicate order rows and flagged anomalies are saved to:
- `src/member3_database/reports/rejected_order_duplicates.csv`
- `src/member3_database/reports/flagged_and_rejected_records.csv`
- `src/member3_database/reports/data_load.log`
- `src/member3_database/reports/load_summary.json`

### Step 4: Run database validation and generate report

```bash
python src/member3_database/validation.py
```

Outputs `src/member3_database/reports/database_validation_report.md` and `validation_results.json`.

You can also run SQL checks directly in MySQL:

```bash
mysql -u root -p ShopSphere_Ecommerce_DB < src/member3_database/database_validation.sql
```

---

## 7. SQL Views Available for Member 4

All revenue views pre-aggregate `Order_Items` and `Payments` separately by `order_id` before joining, guaranteeing **zero double-counting** when orders contain multiple items or payment transactions.

### Business Analysis Views (17)
1. `vw_kpi_total_orders`
2. `vw_kpi_total_revenue`
3. `vw_sales_website_vs_mobile`
4. `vw_monthly_revenue`
5. `vw_daily_revenue`
6. `vw_top_10_selling_products`
7. `vw_top_10_customers`
8. `vw_category_wise_sales`
9. `vw_payment_method_summary`
10. `vw_failed_payment_report`
11. `vw_cancelled_orders`
12. `vw_pending_deliveries`
13. `vw_delivered_vs_returned_orders`
14. `vw_city_wise_sales`
15. `vw_repeat_customers`
16. `vw_low_stock_high_sales_products`
17. `vw_order_payment_mismatches`

### Reconciliation Views (6 + Summary)
- `vw_recon_orders_without_payments`
- `vw_recon_orphan_payments`
- `vw_recon_amount_mismatches`
- `vw_recon_cancelled_with_success_payment`
- `vw_recon_paid_without_delivery`
- `vw_recon_cancelled_marked_delivered`
- `vw_recon_summary`

Example usage:

```sql
USE ShopSphere_Ecommerce_DB;
SELECT * FROM vw_kpi_total_revenue;
SELECT * FROM vw_sales_website_vs_mobile;
SELECT * FROM vw_recon_summary;
```

---

## 8. Member 4 Handover

See [reports/member4_handover.md](reports/member4_handover.md) for table structures, relationship diagrams, actual imported row counts, known upstream data-quality findings, reconciliation SQL instructions, and Python/Power BI/Excel connection snippets.
