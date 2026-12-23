# ShopSphere – Final Hackathon Submission Document

**Project:** ShopSphere Unified E-Commerce Data Integration Platform (Day 03 Hackathon)  
**Repository:** https://github.com/Anandcvv05/E-COMMERCE-DATA-INTEGRATION-CHALLENGE-  
**Submission Date:** 2026-12-23  
**Database Engine:** MySQL 8.0.46 (`ShopSphere_Ecommerce_DB`)

---

## 1. Team Members & End-to-End Ownership

| Member | Name | Role | Folder | Status |
|---|---|---|---|---|
| **Member 1** | Tanya | Data Integration Engineer | `src/member1_integration/` | Completed & merged (`main`) |
| **Member 2** | Anand | Python Developer | `src/member2_cleaning/` | Completed & merged (PR #1) |
| **Member 3** | Lokeshwar | Database Engineer | `src/member3_database/` | Completed, live MySQL validated & merged (PR #2) |
| **Member 4** | Data Analyst | BI, SQL & Reconciliation | `src/member4_analytics/` | Completed, live MySQL validated & pushed (`member4-business-analytics`, pending final PR merge) |

---

## 2. End-to-End Platform Architecture

```mermaid
flowchart LR
    S1["6 Raw CSV Sources (data/raw/)"] --> M1["Member 1: Profiling, Mapping & Integration"]
    M1 --> I1["unified_orders.csv + product_id_mapping.csv"]
    I1 --> M2["Member 2: Python Cleaning & Validation"]
    M2 --> C1["8 Cleaned CSVs (data/cleaned/) + Rejected Duplicates"]
    C1 --> M3["Member 3: MySQL 8.0 DB (ShopSphere_Ecommerce_DB)"]
    M3 --> DB["6 Tables, 5 FKs, 26 Indexes, 24 SQL Views"]
    DB --> M4["Member 4: Analytics, Reconciliation & Dashboards"]
    M4 --> OUT["BI Report + Recon CSV + 8 Charts + HTML & Excel Dashboards"]
```

---

## 3. Verified Live Results Summary (MySQL 8.0.46)

### A. Database Load & Integrity (Member 3)

| Table | Source CSV (`data/cleaned/`) | CSV Rows | Live MySQL Rows | Notes |
|---|---|---:|---:|---|
| `Customers` | `customer_master.csv` | 60 | **60** | 5 duplicate profile pairs preserved (`CUST056`–`CUST060`) |
| `Products` | `product_master.csv` | 20 | **20** | Exact match, 0 nulls |
| `Orders` | `unified_orders.csv` | 220 | **210** | 10 duplicate `source_order_id` rows rejected & logged |
| `Order_Items` | `unified_orders.csv` | 220 | **210** | 1 line item per deduplicated order; `PROD999`/`ITEM999` preserved via `source_product_code` |
| `Payments` | `payment_transactions.csv` | 200 | **200** | 196 matched + 4 orphan payments preserved (`order_id = NULL`) |
| `Deliveries` | `delivery_information.csv` | 189 | **189** | 189/189 matched, 0 orphans |

- **Idempotency Test:** `load_data.py` run twice → identical row counts, **0 duplicates inserted**.
- **Integrity Checks:** **0** duplicate PK/UNIQUE violations, **0** invalid non-NULL FKs, **24 / 24** SQL views PASS.

### B. Business KPIs (Member 4 — Cross-Checked Against Member 3 Views, 0.00 Variance)

| KPI | Verified Live Value |
|---|---|
| Total Orders | **210** (Website: **115** [54.76%] / Mobile: **95** [45.24%]) |
| Order Status Split | Delivered: **85**, Shipped: **49**, Confirmed: **31**, Cancelled: **30**, Returned: **15** |
| Gross Valid Order Value (`qty > 0`) | **INR 830,046.00** (Website: INR 567,938.00 [68.42%] / Mobile: INR 262,108.00 [31.58%]) |
| Net Active Order Value (excl. Cancelled/Returned) | **INR 605,793.00** |
| Gross / Active Average Order Value (AOV) | **INR 3,952.60** / **INR 3,671.47** |
| Matched Successful Payment Revenue | **INR 532,890.60** |
| Orphan Unmatched Success Payments | **INR 6,396.00** (4 UPI payments: `WEB9991`–`WEB9994`) |
| Total Success Payments (All) | **INR 539,286.60** (`148` Success, `24` Failed, `16` Refunded, `12` Pending) |
| Refunded Matched Amount | **INR 68,863.00** |
| Top Product (Revenue) | **Wireless Bluetooth Headphones** (`PROD101`) — **INR 119,952.00** (48 units) |
| Top Category | **Electronics** — **INR 264,908.00** (31.91%) |
| Low-Stock Priority Alerts | **8** products (`CRITICAL RESTOCK` / `HIGH DEMAND - LOW STOCK`) |
| Customers (Profiles / Ordering / Repeat) | **60** / **51** / **49** |
| Top Customer | **Nikhil Sharma** (`CUST042`) — **INR 43,491.00** (3 orders) |
| Top City | **Delhi** — **INR 162,636.00** (25 orders) |
| Best Courier Delivery Rate | **Delhivery** — **55.88%** delivered (19 / 34 shipments) |

### C. Order Reconciliation Engine (All 6 Checks — Exact Match vs `vw_recon_summary`)

| Check | Issue Count | Key Finding |
|---|---:|---|
| 1. Orders Without Payment Records | **14** | Zero matching rows in `Payments` |
| 2. Payments Without Matching Orders | **4** | `PAY3197`–`PAY3200` (`WEB9991`–`WEB9994`, INR 1,599.00 each) |
| 3. Order / Payment Amount Mismatches | **11** | `ORD0088` (`qty = -1`, paid INR 1,797.00) + 10 orders with 10% payment shortfall |
| 4. Cancelled Orders With Successful Payments | **2** | `ORD0010` (`PAY3010`, INR 1,499.00) & `ORD0150` (`PAY3136`, INR 4,998.00) |
| 5. Paid Orders Without Delivery Records | **13** | Successful payment > 0, no record in `Deliveries` |
| 6. Cancelled Orders Marked As Delivered | **1** | `ORD0010` (`DEL4009`, Delhivery) |
| **Total Exception Records** | **45** | Across **37** unique orders + 4 orphan payments |

---

## 4. Transparent Disclosures & Limitations

1. **Upstream Date & Mobile Coercion (Member 2):** `data/cleaned/` contains coerced `NULL` dates (`order_date`: 137/210 in `Orders`, `payment_date`: 149/200, `dispatch_date`: 147/189, `delivery_date`: 161/189, `registration_date`: 38/60) and 12 `NULL` customer `mobile_number`s due to `pd.to_datetime(..., dayfirst=True)` without `format="mixed"` and missing leading-`0` handling. Time-series views explicitly retain `'Unknown (Missing Date)'`.
2. **Yearly Comparison:** Only single-year (2026) partial dated orders exist, so YoY growth cannot be computed reliably.
3. **Dashboard Tooling:** Power BI Desktop is **not installed** in this environment; two genuine, interactive, live-MySQL-refreshable dashboards are delivered instead:
   - Interactive HTML Dashboard: `src/member4_analytics/dashboard/index.html` (works offline, 5 live filters, 6 tabs).
   - Executive Excel Dashboard: `src/member4_analytics/dashboard/ShopSphere_Management_Dashboard.xlsx` (KPI formulas, 6 native Excel charts, AutoFilters).
4. **Security:** No database passwords or `.env` files are committed anywhere in the repository.

---

## 5. 3-Minute Live Demo Script for Guide Evaluation

1. **Show Pipeline Structure** (`src/member1_integration/`, `src/member2_cleaning/`, `src/member3_database/`, `src/member4_analytics/`).
2. **Show Live MySQL Database & Validation:**
   ```powershell
   python src/member3_database/validation.py
   ```
   Highlight: **6 tables, 5 FKs, 26 indexes, 24/24 SQL views PASS, 0 duplicates.**
3. **Run Order Reconciliation Engine Live:**
   ```powershell
   python src/member4_analytics/reconciliation_engine.py
   ```
   Highlight: **45 exceptions across 6 business checks matching Member 3's `vw_recon_summary`.**
4. **Open Interactive Management Dashboard:**
   ```powershell
   Start-Process "src\member4_analytics\dashboard\index.html"
   ```
   Demonstrate filtering by **Source System (`Website` vs `Mobile`)**, **City (`Delhi`)**, **Category (`Electronics`)**, and **Reconciliation tab** (`ORD0010` triple-conflict & `ORD0088` negative-quantity anomaly).
5. **Show Executive Excel Dashboard & Reports:**
   - `src/member4_analytics/dashboard/ShopSphere_Management_Dashboard.xlsx`
   - `src/member4_analytics/reports/business_intelligence_report.md`
   - `src/member4_analytics/screenshots/` (8 Matplotlib charts)

---

## 6. Key Deliverable Links (Repository Paths)

| Deliverable | Path |
|---|---|
| Member 1 Integration & Mapping | `src/member1_integration/`, `reports/data_mapping_document.md`, `reports/source_data_profiling_report.md` |
| Member 2 Cleaning & Quality Report | `src/member2_cleaning/`, `reports/member2/Final_Data_Quality_Report.xlsx`, `Handover_notes to Member 3` |
| Member 3 MySQL Database & Views | `src/member3_database/schema.sql`, `business_views.sql`, `reports/database_validation_report.md`, `reports/member4_handover.md` |
| Member 4 SQL Analytics Suite | `src/member4_analytics/*.sql` (7 files, 45 live queries) |
| Member 4 Reconciliation Engine | `src/member4_analytics/reconciliation_engine.py`, `reports/reconciliation_report.csv` |
| Member 4 BI & Executive Reports | `src/member4_analytics/reports/business_intelligence_report.md`, `executive_summary.md` |
| Member 4 Dashboards | `src/member4_analytics/dashboard/index.html`, `ShopSphere_Management_Dashboard.xlsx` |
| Member 4 Charts | `src/member4_analytics/screenshots/` (8 PNG charts) |

---

## 7. GitHub Status

- **PR #1 (Member 2):** Merged into `main`.
- **PR #2 (Member 3):** Merged into `main` (`5c973ef`).
- **Member 4 (`member4-business-analytics`):** Pushed & ready to merge via Pull Request:
  https://github.com/Anandcvv05/E-COMMERCE-DATA-INTEGRATION-CHALLENGE-/pull/new/member4-business-analytics
