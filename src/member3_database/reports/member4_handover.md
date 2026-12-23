# Handover Guide for Member 4 – Jabi (Data Analyst)

**From:** Member 3 – Lokeshwar (Database Engineer)  
**To:** Member 4 – Jabi (Data Analyst)  
**Stage Transition:** Stage 04 (MySQL Database Engineering) → Stage 05 (Business Analysis, Reconciliation & Dashboarding)

---

## 1. Database Details & Current Status

- **Database Name:** `ShopSphere_Ecommerce_DB`
- **DBMS:** MySQL 8.0+ (`InnoDB`, `utf8mb4` / `utf8mb4_0900_ai_ci`)
- **Schema & View Scripts:** `src/member3_database/` (`create_database.py`, `schema.sql`, `business_views.sql`, `reconciliation_queries.sql`)
- **Current Execution Status:**
  - **LIVE & VERIFIED on MySQL `8.0.46`** (`127.0.0.1:3306`).
  - Database created, all 6 tables, 5 foreign keys, 26 non-duplicate indexes, and 24 SQL views deployed cleanly.
  - Member 2's actual `data/cleaned/` CSVs loaded twice (`load_data.py`) confirming **zero duplicates on re-run**.
  - `validation.py`, `indexes.sql`, `database_validation.sql`, and `reconciliation_queries.sql` all passed live (24/24 views PASS, 0 duplicate PK/UNIQUE violations, 0 invalid non-NULL FKs).

---

## 2. How to Connect to `ShopSphere_Ecommerce_DB`

### Option A: One-Time Setup (if not yet loaded locally)

```powershell
Copy-Item src/member3_database/.env.example src/member3_database/.env
# Edit src/member3_database/.env and set MYSQL_PASSWORD
python src/member3_database/create_database.py
python src/member3_database/load_data.py
python src/member3_database/validation.py
```

### Option B: Connect from Python (Pandas + `mysql-connector-python`)

> **Windows Tip:** Use `mysql.connector` directly if Windows Application Control blocks SQLAlchemy's `_cache_key_cy` DLL.

```python
import pandas as pd
import sys
sys.path.insert(0, "src/member3_database")
from database_connection import get_connection

conn = get_connection(include_database=True)
df_kpi = pd.read_sql("SELECT * FROM vw_kpi_total_revenue", conn)
df_channel = pd.read_sql("SELECT * FROM vw_sales_website_vs_mobile", conn)
df_recon = pd.read_sql("SELECT * FROM vw_recon_summary", conn)
conn.close()
```

### Option C: Connect from Power BI Desktop / Excel / MySQL Workbench / DBeaver

- **Server:** `127.0.0.1` (Port `3306`)
- **Database:** `ShopSphere_Ecommerce_DB`
- **Authentication:** Database user (`root` or read-only analyst user) + local password
- **Tip:** Import the pre-built SQL views (`vw_*`) directly as clean, double-count-free dashboard tables!

---

## 3. Six Table Structures & Actual Imported Counts

*(Live counts verified directly from MySQL `8.0.46` after loading Member 2's `data/cleaned/` CSVs — see [database_validation_report.md](database_validation_report.md).)*

| Table | Source CSV (`data/cleaned/`) | Actual Rows | Primary Key | Key Columns |
|---|---|---:|---|---|
| `Customers` | `customer_master.csv` | **60** | `customer_id` | `customer_id`, `customer_name`, `email`, `mobile_number`, `city`, `registration_date` |
| `Products` | `product_master.csv` | **20** | `product_id` | `product_id`, `product_name`, `category`, `brand`, `unit_price`, `stock_quantity` |
| `Orders` | `unified_orders.csv` (deduped) | **210** | `order_id` | `order_id`, `source_order_id` (`UNIQUE`), `customer_id` (FK, NULLable), `customer_mobile_raw`, `order_date`, `order_status`, `source_system` |
| `Order_Items` | `unified_orders.csv` (deduped) | **210** | `order_item_id` | `order_item_id`, `order_id` (FK), `line_number`, `product_id` (FK, NULLable), `source_product_code`, `quantity`, `unit_price`, `line_amount` (generated `STORED`) |
| `Payments` | `payment_transactions.csv` | **200** | `payment_id` | `payment_id`, `order_id` (FK, NULLable), `order_reference`, `payment_date`, `payment_method`, `payment_amount`, `payment_status` |
| `Deliveries` | `delivery_information.csv` | **189** | `delivery_id` | `delivery_id`, `order_id` (FK, NULLable), `order_reference`, `courier_partner`, `dispatch_date`, `delivery_date`, `delivery_status` |

---

## 4. Primary & Foreign Key Relationships

```text
Customers  (1) ──< (N) Orders       Orders.customer_id      -> Customers.customer_id  (ON DELETE SET NULL, nullable)
Orders     (1) ──< (N) Order_Items  Order_Items.order_id    -> Orders.order_id        (ON DELETE CASCADE, NOT NULL)
Products   (1) ──< (N) Order_Items  Order_Items.product_id  -> Products.product_id    (ON DELETE SET NULL, nullable)
Orders     (1) ──< (N) Payments     Payments.order_id       -> Orders.order_id        (ON DELETE SET NULL, nullable)
Orders     (1) ──< (N) Deliveries   Deliveries.order_id     -> Orders.order_id        (ON DELETE SET NULL, nullable)
```

- **1:N Support:** `Orders` has **no** UNIQUE restriction on `Payments.order_id` or `Deliveries.order_id`, supporting multiple payment attempts, partial payments, refunds, and re-shipments.
- **Original Lineage Preserved:** Always use `Orders.source_order_id` (`WEB*`/`MOB*`) when displaying original channel IDs, and `Payments.order_reference` / `Deliveries.order_reference` when auditing orphan transactions.

---

## 5. Available SQL Views (24 Total — Zero Double-Counting)

Every order-level revenue view pre-aggregates `Order_Items` and `Payments` separately by `order_id` in CTEs before joining, preventing revenue inflation if orders ever have multiple items or multiple payments.

### Business Analysis Views (17)

| # | View Name | Business Question Answered |
|---|---|---|
| 1 | `vw_kpi_total_orders` | Total orders, channel & status breakdown, distinct customers |
| 2 | `vw_kpi_total_revenue` | Gross valid order value, net active value, collected matched revenue, orphan success payments, refunded amount |
| 3 | `vw_sales_website_vs_mobile` | Website vs Mobile orders, units, value, collected revenue, AOV, share % |
| 4 | `vw_monthly_revenue` | Monthly order count & revenue (`NULL` dates grouped as `'Unknown (Missing Date)'`) |
| 5 | `vw_daily_revenue` | Daily order count & revenue (`NULL` dates preserved) |
| 6 | `vw_top_10_selling_products` | Top 10 products by valid sales value and units sold |
| 7 | `vw_top_10_customers` | Top 10 customers by purchase value, orders, and paid amount |
| 8 | `vw_category_wise_sales` | Category-wise orders, units, gross/net sales, share % |
| 9 | `vw_payment_method_summary` | Method-wise attempts, Success/Failed/Refunded/Pending breakdown & success rate % |
| 10 | `vw_failed_payment_report` | All failed payments with order & customer lineage |
| 11 | `vw_cancelled_orders` | Cancelled orders with order value, payment statuses, and delivery statuses |
| 12 | `vw_pending_deliveries` | `Pending` and `In Transit` deliveries with courier & customer details |
| 13 | `vw_delivered_vs_returned_orders` | `Delivered` vs `Returned` counts from both `Orders` and `Deliveries` |
| 14 | `vw_city_wise_sales` | City-wise customers, orders, gross/net order value, collected revenue |
| 15 | `vw_repeat_customers` | Customers with `> 1` order, purchase value, min/max known order dates |
| 16 | `vw_low_stock_high_sales_products` | Inventory velocity with `stock_alert_status` (`CRITICAL RESTOCK`, `HIGH DEMAND - LOW STOCK`, etc.) |
| 17 | `vw_order_payment_mismatches` | Full order-to-payment match status (`MATCH`, `MISMATCH`, `MISSING PAYMENT`, `NO SUCCESSFUL PAYMENT`) |

### Reconciliation Views (6 + Summary)

| View Name | Discrepancy Identified | Live Count |
|---|---|---:|
| `vw_recon_orders_without_payments` | Orders with zero payment records | 14 |
| `vw_recon_orphan_payments` | Payments with `order_id IS NULL` (`WEB9991`–`WEB9994`) | 4 |
| `vw_recon_amount_mismatches` | Orders where successful payment sum differs from valid order amount by `> ₹0.01` | 11 |
| `vw_recon_cancelled_with_success_payment` | Cancelled orders with `Success` payment (`ORD0010`, `ORD0150`) | 2 |
| `vw_recon_paid_without_delivery` | Paid orders with zero delivery records | 13 |
| `vw_recon_cancelled_marked_delivered` | Cancelled orders marked `Delivered` (`ORD0010`) | 1 |
| `vw_recon_summary` | Combined exception-count KPI table for dashboard cards | 6 rows |

Run standalone copies of all reconciliation & audit queries via `src/member3_database/reconciliation_queries.sql`.

---

## 6. Known Data-Quality Issues to Highlight in Your Dashboard

1. **Duplicate `source_order_id`s removed on load (10 rows):** `data/cleaned/unified_orders.csv` still contained 10 duplicate pairs; `load_data.py` deduplicates cleanly on `source_order_id` (resulting in **115 Website + 95 Mobile = 210 unique orders**) and logs rejected rows to `reports/rejected_order_duplicates.csv`.
2. **Missing Dates & Mobile Numbers (Upstream Member 2 Issue):** `data/cleaned/` contains many `NULL` dates (`registration_date`: 38/60, `order_date`: 137/210 in `Orders` [143/220 in CSV], `payment_date`: 149/200, `dispatch_date`: 147/189, `delivery_date`: 161/189) and 12 `NULL` customer `mobile_number`s due to Member 2's `cleaning.py` parsing mixed formats without `format="mixed"` and not stripping leading `0` on 11-digit mobiles. Dashboard time-series charts should note this (or show the `'Unknown (Missing Date)'` bucket from `vw_monthly_revenue` / `vw_daily_revenue`)!
3. **Preserved Business Anomalies (Do NOT silently drop):**
   - `ORD0088` (`WEB1088`): `quantity = -1` (line_amount `₹-599.00`), while customer paid `₹1,797.00` (3 × `₹599.00`).
   - `ORD0063` (`WEB1063`, `PROD999`) & `ORD0178` (`MOB2058`, `ITEM999`): `product_id = NULL`, `source_product_code` preserved.
   - `5` orders with missing `customer_id`.
   - `4` orphan payments (`PAY3197`–`PAY3200`, `WEB9991`–`WEB9994`, ₹1,599.00 each).
   - `5` duplicate customer profiles (`CUST056`–`CUST060` matching earlier customers).

---

## 7. Quick Verification Query Pack for Your Dashboard KPIs

```sql
USE ShopSphere_Ecommerce_DB;

SELECT * FROM vw_kpi_total_orders;
SELECT * FROM vw_kpi_total_revenue;
SELECT * FROM vw_sales_website_vs_mobile;
SELECT * FROM vw_monthly_revenue;
SELECT * FROM vw_top_10_selling_products;
SELECT * FROM vw_top_10_customers;
SELECT * FROM vw_category_wise_sales;
SELECT * FROM vw_payment_method_summary;
SELECT * FROM vw_city_wise_sales;
SELECT * FROM vw_recon_summary;
```

**Live Verified Headline Numbers (MySQL `8.0.46`):**
- Total Orders: **210** (Website: **115** / Mobile: **95**; Distinct Known Customers: **51**)
- Gross Valid Order Value (`qty > 0`): **₹8,30,046.00** (Website: ₹5,67,938.00 [68.42%] / Mobile: ₹2,62,108.00 [31.58%])
- Net Active Order Value (excl. Cancelled/Returned): **₹6,05,793.00**
- Collected Matched Revenue (`Success` payments): **₹5,32,890.60** (+ ₹6,396.00 orphan success payments = **₹5,39,286.60** total)
- Refunded Matched Amount: **₹68,863.00**
- Flagged Negative Line-Item Amount (`ORD0088`): **₹-599.00**
