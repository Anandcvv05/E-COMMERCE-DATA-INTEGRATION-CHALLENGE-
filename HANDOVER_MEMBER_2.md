# Handover Guide for Member 2 – Anand (Python Developer)

**From:** Member 1 – Tanya (Data Integration Engineer)  
**To:** Member 2 – Anand (Python Developer)  
**Stage Transition:** Stage 02 (Data Mapping & Integration) → Stage 03 (Data Cleaning & Transformation)

---

## 1. What Member 1 Has Completed

All Stage 01 (Source Data Discovery) and Stage 02 (Data Mapping & Integration) deliverables are ready in the repository:

| Deliverable | Path | Description |
|---|---|---|
| Source Datasets (6 CSVs) | `data/raw/` | `website_orders.csv` (120), `mobile_orders.csv` (100), `customer_master.csv` (60), `product_master.csv` (20), `payment_transactions.csv` (200), `delivery_information.csv` (189) |
| Product ID Crosswalk | `data/mapping/product_id_mapping.csv` | Maps mobile `item_code` (`ITEM501`–`ITEM520`) to `product_id` (`PROD101`–`PROD120`) |
| Unified Orders Dataset | `data/integrated/unified_orders.csv` | 220 combined rows (120 Website + 100 Mobile) with `source_system` column |
| Source Profiling Report | `reports/source_data_profiling_report.md` | Record counts, inferred types, missing values, and duplicate counts |
| Data Mapping Document | `reports/data_mapping_document.md` | Schema mapping and cross-table key relationships |
| Integration Scripts | `src/member1_integration/` | `generate_source_data.py`, `profile_source_data.py`, `integrate_orders.py` |

---

## 2. Input Schema You Will Work With

### Primary Input: `data/integrated/unified_orders.csv` (220 rows)
- `unified_order_id`: Surrogate ID (`ORD0001`–`ORD0220`)
- `source_order_id`: Original `WEB1001`.. / `MOB2001`.. ID (**use this to join with `payment_transactions.csv` and `delivery_information.csv` via `order_reference`**, and to deduplicate orders!)
- `source_system`: `"Website"` or `"Mobile"`
- `customer_id`: Mapped `CUST*` ID (blank for 2 website orders & 3 mobile orders)
- `customer_mobile_raw`: Raw mobile string for mobile orders
- `product_id`: Mapped `PROD*` ID (blank for 1 unmapped mobile `ITEM999`; `PROD999` present on 1 website order)
- `source_product_code`: Original `PROD*` or `ITEM*` code
- `order_date`: Raw date string (mixed formats)
- `quantity`: Raw quantity string
- `unit_price`: Raw price string
- `order_status`: `Confirmed`, `Shipped`, `Delivered`, `Cancelled`, `Returned`

### Supporting Raw Inputs (`data/raw/`)
- `customer_master.csv` (60 rows)
- `product_master.csv` (20 rows)
- `payment_transactions.csv` (200 rows)
- `delivery_information.csv` (189 rows)

---

## 3. Known Data Quality Issues to Clean in Task 2

Member 1 intentionally preserved raw values and duplicates so your cleaning pipeline can handle and report them cleanly:

1. **Duplicate Records:**
   - `website_orders.csv`: **5** exact duplicate rows (`source_order_id` repeats).
   - `mobile_orders.csv`: **5** exact duplicate rows (`source_order_id` repeats).
   - `customer_master.csv`: **5** duplicate customer rows under different `customer_id` values (`CUST056`–`CUST060`) sharing normalized 10-digit mobile numbers with earlier customers.
2. **Inconsistent Mobile Numbers:**
   - `customer_master.csv` (`mobile_number`) and `unified_orders.csv` (`customer_mobile_raw`) contain `+91-`, `+91 `, leading `0`, `91`, and plain 10-digit formats. Standardize to a single format (e.g., 10-digit or `+91XXXXXXXXXX`).
3. **Mixed Date Formats:**
   - Dates appear in `%Y-%m-%d`, `%d/%m/%Y`, `%d-%m-%Y`, and `%m/%d/%Y` across orders, customers, payments, and deliveries. Standardize all dates to `YYYY-MM-DD`.
4. **Dirty Numeric Formats & Invalid Quantities:**
   - `unified_orders.csv` has **4** rows (`unit_price` / `selling_price`) with currency symbols/commas (e.g., `₹1,299.00`).
   - `website_orders.csv` has **1** row with negative quantity (`-1`).
5. **Missing / Invalid References:**
   - **2** Website orders with blank `customer_id`.
   - **3** Mobile orders with blank/unmatched `customer_id` (missing mobile or unknown `9999900000`).
   - **1** Website order with invalid `product_id = PROD999` and **1** Mobile order with unmapped `source_product_code = ITEM999` (`product_id` is blank).
   - `customer_master.csv` has **1** missing `email` and **1** missing `city`.
6. **Payment & Delivery Discrepancies (for validation & reporting):**
   - Orders with missing payment records (~7% of orders).
   - **4** orphan payments in `payment_transactions.csv` (`WEB9991`–`WEB9994`) with no matching order.
   - Payment amount mismatches (e.g., order total ₹5,000 vs. payment ₹4,500).
   - Cancelled orders with `Success` payment status.
   - Paid orders missing delivery records (~10% of orders) and Cancelled orders marked `Delivered` in `delivery_information.csv`.

---

## 4. Suggested Folder Conventions for Member 2

To keep the repository clean for Member 3 (Lokeshwar – Database Engineer) and Member 4 (Jabi – Data Analyst):
- Place your Python cleaning scripts in: `src/member2_cleaning/`
- Save cleaned CSVs in: `data/cleaned/` (e.g., `customers_clean.csv`, `products_clean.csv`, `orders_clean.csv`, `payments_clean.csv`, `deliveries_clean.csv`)
- Save your data-quality report & validation results in: `reports/` (e.g., `reports/data_quality_report.md`, `reports/validation_results.csv`)
- Commit your work with prefix: `member 2: <summary>`

---

## 5. Quick Verification Commands (Member 1 Pipeline)

```bash
python src/member1_integration/generate_source_data.py
python src/member1_integration/profile_source_data.py
python src/member1_integration/integrate_orders.py
```
