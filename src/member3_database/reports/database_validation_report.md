# ShopSphere Database Validation Report

- **Database:** `ShopSphere_Ecommerce_DB`
- **Target Engine:** MySQL 8.0+ (detected locally: `mysql.exe Ver 8.0.46`, Windows service `MySQL80` running on `127.0.0.1:3306`)
- **Prepared By:** Member 3 – Lokeshwar (Database Engineer)
- **Source Data Directory:** `data/cleaned/` (Member 2's actual cleaned CSV outputs)
- **Report Date:** `2026-12-23`

> [!IMPORTANT]
> **Execution Status — Live MySQL Tests Pending Local Credentials**
> - **Live MySQL Execution:** **NOT YET EXECUTED** — `root@localhost` returned `ERROR 1045 (28000): Access denied for user 'root'@'localhost' (using password: NO)`. No credentials were guessed, bypassed, or reset.
> - **Pre-Flight Checks Executed:** Python syntax checks (`py_compile`), `mysql-connector-python` (v26.10.0) import verification, SQL statement parsing across all 6 `.sql` files (including `DELIMITER $$` stored procedure parsing), helper unit assertions, and a read-only in-memory simulation of `load_data.py` against Member 2's actual cleaned CSVs in `data/cleaned/`.
> - Once local credentials are added to `src/member3_database/.env`, running `create_database.py`, `load_data.py`, and `validation.py` will **automatically overwrite this report with live MySQL query results**.

---

## 1. Completed Pre-Flight Checks (Executed)

| Check | Result | Notes |
|---|---|---|
| Repository & Member 2 file inspection | **PASS** | All 8 CSVs in `data/cleaned/` inspected; Member 1 & 2 files untouched |
| Python `py_compile` (4 scripts) | **PASS** | `database_connection.py`, `create_database.py`, `load_data.py`, `validation.py` |
| `mysql-connector-python` import | **PASS** | Version `26.10.0` loaded cleanly (SQLAlchemy moved to lazy import after Windows App Control blocked `_cache_key_cy`) |
| SQL script statement parsing (6 files) | **PASS** | `create_tables.sql` (8), `schema.sql` (8), `indexes.sql` (23, incl. `DELIMITER $$` block), `business_views.sql` (25; 24 views), `database_validation.sql` (13), `reconciliation_queries.sql` (11) |
| Loader converter assertions | **PASS** | Mobile `.0` stripping, NULL/NaT handling, `₹` decimal conversion, negative integer preservation |
| Live MySQL DDL, import, duplicate test, views | **PENDING** | Requires `MYSQL_PASSWORD` in `src/member3_database/.env` |

---

## 2. Source-to-Database Expected Counts (CSV Pre-Flight Audit)

*Verified read-only from `data/cleaned/`; live MySQL table counts will be written by `validation.py` after import.*

| Target Table | Source Cleaned CSV | CSV Rows | Expected DB Rows | Rejected / Flagged Notes |
|---|---|---:|---:|---|
| `Customers` | `customer_master.csv` | 60 | 60 | All 60 unique `customer_id`s preserved (`CUST056`–`CUST060` flagged as duplicate profiles) |
| `Products` | `product_master.csv` | 20 | 20 | 0 nulls, 0 duplicates |
| `Orders` | `unified_orders.csv` | 220 | 210 | **10 duplicate `source_order_id` rows rejected** (`ORD0116`–`ORD0120`, `ORD0216`–`ORD0220`) to `reports/rejected_order_duplicates.csv` |
| `Order_Items` | `unified_orders.csv` | 220 | 210 | No separate order-items CSV exists in `data/cleaned/`; 1 line item per deduplicated order |
| `Payments` | `payment_transactions.csv` | 200 | 200 | 196 matched to `Orders.order_id`; **4 orphan payments preserved** with `order_id = NULL` |
| `Deliveries` | `delivery_information.csv` | 189 | 189 | 189/189 matched to `Orders.order_id`; 0 orphans |

---

## 3. Data-Quality & Referential Integrity Findings (`data/cleaned/`)

| Validation Check | Count | Handling in Database Design |
|---|---:|---|
| Duplicate `source_order_id` rows in `unified_orders.csv` | **10** | Rejected during `load_data.py` & exported to `rejected_order_duplicates.csv`; prevented at DB level via `UNIQUE (source_order_id)` |
| Orders with NULL `customer_id` (`ORD0028`, `ORD0074`, `ORD0142`, `ORD0164`, `ORD0187`) | **5** | Preserved with `Orders.customer_id = NULL` (strict FK enforced on non-NULL values) |
| Order items with invalid / unmapped product (`ORD0063`: `PROD999`, `ORD0178`: `ITEM999`) | **2** | Preserved with `Order_Items.product_id = NULL` and original `source_product_code` retained |
| Order items with non-positive quantity (`ORD0088`: `quantity = -1`, `unit_price = 599.00`) | **1** | Preserved in `Order_Items` for audit; excluded from valid positive-quantity revenue views |
| Orphan payments without matching orders (`PAY3197`–`PAY3200`: `WEB9991`–`WEB9994`) | **4** | Preserved with `Payments.order_id = NULL` and original `order_reference` retained |
| Orphan deliveries without matching orders | **0** | All 189 delivery records match valid `Orders.source_order_id` values |
| Duplicate customer profiles sharing `email` | **5 pairs** | `CUST003`/`056`, `CUST008`/`057`, `CUST015`/`058`, `CUST026`/`059`, `CUST041`/`060` — preserved (`email` non-UNIQUE) |
| Duplicate customer profiles sharing cleaned `mobile_number` | **4 pairs** | Same pairs except `CUST060` (mobile blanked by upstream cleaning) — preserved (`mobile_number` non-UNIQUE) |

### Missing Values in Member 2's Cleaned CSVs (Upstream Observation)

| File | Column | Null Count | Total Rows | Upstream Cause |
|---|---|---:|---:|---|
| `customer_master.csv` | `email` | 1 | 60 | Source raw missing value |
| `customer_master.csv` | `city` | 1 | 60 | Source raw missing value |
| `customer_master.csv` | `mobile_number` | 12 | 60 | Member 2's `clean_mobile()` did not strip leading `0` from 11-digit numbers |
| `customer_master.csv` | `registration_date` | 38 | 60 | Member 2's `pd.to_datetime(..., dayfirst=True)` without `format='mixed'` coerced mixed formats to `NaT` |
| `unified_orders.csv` | `order_date` | 143 | 220 | Same `pd.to_datetime(..., dayfirst=True)` coercion |
| `payment_transactions.csv` | `payment_date` | 149 | 200 | Same `pd.to_datetime(..., dayfirst=True)` coercion |
| `delivery_information.csv` | `dispatch_date` | 147 | 189 | Same `pd.to_datetime(..., dayfirst=True)` coercion |
| `delivery_information.csv` | `delivery_date` | 161 | 189 | 97 blank in raw + 64 coerced to `NaT` by Member 2 cleaning |

> **Remediation Note:** Member 3 intentionally loaded **only** Member 2's actual `data/cleaned/` CSVs and did NOT substitute raw CSVs. If Member 2 updates `cleaning.py` to use `format="mixed"` and strip leading `0` on 11-digit mobile numbers, re-running `python src/member3_database/load_data.py` will safely backfill every restored value using `INSERT ... ON DUPLICATE KEY UPDATE` with zero duplicates.

---

## 4. Reconciliation Exceptions (CSV Pre-Flight Audit)

| Exception Type | Count | Details |
|---|---:|---|
| Orders without payment records | **14** | Zero matching rows in `Payments` |
| Payments without matching orders (orphans) | **4** | `PAY3197`–`PAY3200` (`WEB9991`–`WEB9994`, ₹1,599.00 each, ₹6,396.00 total) |
| Order / payment amount mismatches | **11** | 1 negative-quantity order (`ORD0088`: paid ₹1,797.00 vs valid ₹0.00) + 10 orders with 10% payment differences |
| Cancelled orders with `Success` payment | **2** | `ORD0010` (`WEB1010`, `PAY3010`, ₹1,499.00) & `ORD0150` (`MOB2030`, `PAY3136`, ₹4,998.00) |
| Paid orders without delivery records | **13** | Orders with `Success` payment > 0 and no row in `Deliveries` |
| Cancelled orders marked `Delivered` | **1** | `ORD0010` (`WEB1010`, `DEL4009`, Delhivery) |

### Order vs Successful Payment Amount Mismatches (Pre-Flight)

| `order_id` | `source_order_id` | `order_status` | Valid Order Amount (₹) | Paid Amount (₹) | Difference (₹) |
|---|---|---|---:|---:|---:|
| `ORD0088` | `WEB1088` | Shipped | 0.00 | 1,797.00 | -1,797.00 |
| `ORD0035` | `WEB1035` | Returned | 5,697.00 | 5,127.30 | 569.70 |
| `ORD0125` | `MOB2005` | Shipped | 4,998.00 | 4,498.20 | 499.80 |
| `ORD0103` | `WEB1103` | Delivered | 3,999.00 | 3,599.10 | 399.90 |
| `ORD0210` | `MOB2090` | Delivered | 2,499.00 | 2,249.10 | 249.90 |
| `ORD0193` | `MOB2073` | Shipped | 2,199.00 | 1,979.10 | 219.90 |
| `ORD0142` | `MOB2022` | Delivered | 1,598.00 | 1,438.20 | 159.80 |
| `ORD0086` | `WEB1086` | Delivered | 1,399.00 | 1,259.10 | 139.90 |
| `ORD0018` | `WEB1018` | Delivered | 1,347.00 | 1,212.30 | 134.70 |
| `ORD0159` | `MOB2039` | Delivered | 699.00 | 629.10 | 69.90 |
| `ORD0176` | `MOB2056` | Delivered | 599.00 | 539.10 | 59.90 |

---

## 5. How to Execute Live MySQL Validation Locally

1. Open `src/member3_database/.env` and set your real `MYSQL_PASSWORD`.
2. Run:
   ```powershell
   python src/member3_database/create_database.py
   python src/member3_database/load_data.py
   python src/member3_database/load_data.py   # second run verifies zero duplicates
   python src/member3_database/validation.py  # overwrites this report with LIVE MySQL results
   ```
3. Optional SQL client check:
   ```powershell
   mysql -u root -p ShopSphere_Ecommerce_DB < src/member3_database/database_validation.sql
   ```
