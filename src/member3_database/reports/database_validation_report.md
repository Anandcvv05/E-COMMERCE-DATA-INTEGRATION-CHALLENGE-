# ShopSphere Database Validation Report

- **Database:** `shopsphere_ecommerce_db`
- **MySQL Version:** `8.0.46`
- **Validation Executed:** `2026-12-23 11:29:40`
- **Prepared By:** Member 3 – Lokeshwar (Database Engineer)
- **Source Data Directory:** `data/cleaned/` (Member 2's actual cleaned CSV outputs)

---

## 1. Source-to-Database Record Count Verification

| Table | Source Cleaned CSV | CSV Rows | MySQL Rows | Reconciliation Note |
| --- | --- | --- | --- | --- |
| Customers | customer_master.csv | 60 | 60 | Exact match |
| Products | product_master.csv | 20 | 20 | Exact match |
| Orders | unified_orders.csv | 220 | 210 | 10 duplicate source_order_id rows rejected |
| Order_Items | unified_orders.csv | 220 | 210 | 10 duplicate source_order_id rows rejected |
| Payments | payment_transactions.csv | 200 | 200 | Exact match |
| Deliveries | delivery_information.csv | 189 | 189 | Exact match |

---

## 2. Primary Key & Unique Key Integrity

| Key Column | Duplicate Count | Status |
| --- | --- | --- |
| Customers.customer_id | 0 | PASS |
| Products.product_id | 0 | PASS |
| Orders.order_id | 0 | PASS |
| Order_Items.order_item_id | 0 | PASS |
| Payments.payment_id | 0 | PASS |
| Deliveries.delivery_id | 0 | PASS |
| Orders.source_order_id (UNIQUE) | 0 | PASS |

---

## 3. Foreign Key & Referential Integrity Checks

| Check | Issue Count | Status |
| --- | --- | --- |
| Non-NULL Orders.customer_id missing in Customers | 0 | PASS |
| Non-NULL Order_Items.product_id missing in Products | 0 | PASS |
| Orders with NULL customer_id (preserved exception) | 5 | FLAGGED |
| Order_Items with NULL product_id (preserved exception) | 2 | FLAGGED |
| Payments without matching Order (orphan, preserved) | 4 | FLAGGED |
| Deliveries without matching Order (orphan, preserved) | 0 | FLAGGED |

### Configured Foreign Key Constraints

| Table | Constraint | Column | References |
| --- | --- | --- | --- |
| deliveries | fk_deliveries_order | order_id | orders.order_id |
| order_items | fk_order_items_order | order_id | orders.order_id |
| order_items | fk_order_items_product | product_id | products.product_id |
| orders | fk_orders_customer | customer_id | customers.customer_id |
| payments | fk_payments_order | order_id | orders.order_id |

### Orders Missing `customer_id` (Preserved)

| order_id | source_order_id | source_system | customer_mobile_raw | order_status |
| --- | --- | --- | --- | --- |
| ORD0028 | WEB1028 | Website | NULL | Shipped |
| ORD0074 | WEB1074 | Website | NULL | Delivered |
| ORD0142 | MOB2022 | Mobile | NULL | Delivered |
| ORD0164 | MOB2044 | Mobile | 9999900000 | Delivered |
| ORD0187 | MOB2067 | Mobile | NULL | Delivered |

### Order Items Missing / Invalid `product_id` (Preserved)

| order_item_id | order_id | source_product_code | quantity | unit_price |
| --- | --- | --- | --- | --- |
| OI-ORD0063-1 | ORD0063 | PROD999 | 4 | 3999.00 |
| OI-ORD0178-1 | ORD0178 | ITEM999 | 2 | 2199.00 |

### Orphan Payments Without Matching Orders (Preserved)

| payment_id | order_reference | payment_date | payment_method | payment_amount | payment_status |
| --- | --- | --- | --- | --- | --- |
| PAY3197 | WEB9991 | NULL | UPI | 1599.00 | Success |
| PAY3198 | WEB9992 | NULL | UPI | 1599.00 | Success |
| PAY3199 | WEB9993 | NULL | UPI | 1599.00 | Success |
| PAY3200 | WEB9994 | 2026-08-10 | UPI | 1599.00 | Success |

---

## 4. Missing & Anomalous Values Audit

| Field / Value Check | Count |
| --- | --- |
| Customers.email IS NULL | 1 |
| Customers.mobile_number IS NULL | 12 |
| Customers.city IS NULL | 1 |
| Customers.registration_date IS NULL | 38 |
| Orders.customer_id IS NULL | 5 |
| Orders.order_date IS NULL | 137 |
| Order_Items.product_id IS NULL | 2 |
| Order_Items.quantity <= 0 | 1 |
| Payments.order_id IS NULL (Orphan) | 4 |
| Payments.payment_date IS NULL | 149 |
| Deliveries.order_id IS NULL (Orphan) | 0 |
| Deliveries.dispatch_date IS NULL | 147 |
| Deliveries.delivery_date IS NULL | 161 |

> **Important Upstream Observation (Member 2 `data/cleaned/`):**
> High NULL counts on date columns (`registration_date`, `order_date`, `payment_date`, `dispatch_date`, `delivery_date`) and 12 NULL `mobile_number` values originated inside Member 2's `src/member2_cleaning/cleaning.py` (where `pd.to_datetime(..., dayfirst=True)` without `format='mixed'` coerced valid mixed-format dates to `NaT`, and `clean_mobile()` did not strip leading `0` from 11-digit numbers). Member 3 preserved Member 2's actual cleaned outputs without substituting raw CSVs. If Member 2 re-runs cleaning with `format='mixed'`, re-running `load_data.py` will safely backfill every restored value via `ON DUPLICATE KEY UPDATE`.

### Duplicate Customer Profiles (Preserved — Distinct `customer_id`s)

**Shared `mobile_number`:**

| mobile_number | customer_ids | count |
| --- | --- | --- |
| 9876500411 | CUST003,CUST056 | 2 |
| 9876501096 | CUST008,CUST057 | 2 |
| 9876502055 | CUST015,CUST058 | 2 |
| 9876503562 | CUST026,CUST059 | 2 |

**Shared `email`:**

| email | customer_ids | count |
| --- | --- | --- |
| ananya.sharma15@example.com | CUST015,CUST058 | 2 |
| kavya.singh41@example.com | CUST041,CUST060 | 2 |
| pooja.sharma3@example.com | CUST003,CUST056 | 2 |
| rohan.singh8@example.com | CUST008,CUST057 | 2 |
| siddharth.singh26@example.com | CUST026,CUST059 | 2 |

---

## 5. Order & Payment Reconciliation Summary

| Exception Type | Count |
| --- | --- |
| Orders Without Payment Records | 14 |
| Payments Without Matching Orders | 4 |
| Order / Payment Amount Mismatches | 11 |
| Cancelled Orders With Success Payment | 2 |
| Paid Orders Without Delivery Records | 13 |
| Cancelled Orders Marked As Delivered | 1 |

### Detailed Order vs Successful Payment Amount Mismatches

| order_id | source_order_id | order_status | order_amount | successful_paid_amount | payment_difference |
| --- | --- | --- | --- | --- | --- |
| ORD0088 | WEB1088 | Shipped | 0.00 | 1797.00 | -1797.00 |
| ORD0035 | WEB1035 | Returned | 5697.00 | 5127.30 | 569.70 |
| ORD0125 | MOB2005 | Shipped | 4998.00 | 4498.20 | 499.80 |
| ORD0103 | WEB1103 | Delivered | 3999.00 | 3599.10 | 399.90 |
| ORD0210 | MOB2090 | Delivered | 2499.00 | 2249.10 | 249.90 |
| ORD0193 | MOB2073 | Shipped | 2199.00 | 1979.10 | 219.90 |
| ORD0142 | MOB2022 | Delivered | 1598.00 | 1438.20 | 159.80 |
| ORD0086 | WEB1086 | Delivered | 1399.00 | 1259.10 | 139.90 |
| ORD0018 | WEB1018 | Delivered | 1347.00 | 1212.30 | 134.70 |
| ORD0159 | MOB2039 | Delivered | 699.00 | 629.10 | 69.90 |
| ORD0176 | MOB2056 | Delivered | 599.00 | 539.10 | 59.90 |

---

## 6. Database Indexes Verified

| Table | Index Name | Unique? | Columns |
| --- | --- | --- | --- |
| customers | idx_customers_city | NO | city |
| customers | idx_customers_mobile_number | NO | mobile_number |
| customers | PRIMARY | YES | customer_id |
| deliveries | fk_deliveries_order | NO | order_id |
| deliveries | idx_deliveries_courier_partner | NO | courier_partner |
| deliveries | idx_deliveries_delivery_status | NO | delivery_status |
| deliveries | idx_deliveries_order_reference | NO | order_reference |
| deliveries | PRIMARY | YES | delivery_id |
| order_items | fk_order_items_product | NO | product_id |
| order_items | PRIMARY | YES | order_item_id |
| order_items | uq_order_items_order_line | YES | order_id, line_number |
| orders | fk_orders_customer | NO | customer_id |
| orders | idx_orders_order_date | NO | order_date |
| orders | idx_orders_order_status | NO | order_status |
| orders | idx_orders_source_date | NO | source_system, order_date |
| orders | idx_orders_source_system | NO | source_system |
| orders | PRIMARY | YES | order_id |
| orders | uq_orders_source_order_id | YES | source_order_id |
| payments | fk_payments_order | NO | order_id |
| payments | idx_payments_order_reference | NO | order_reference |
| payments | idx_payments_payment_date | NO | payment_date |
| payments | idx_payments_payment_method | NO | payment_method |
| payments | idx_payments_payment_status | NO | payment_status |
| payments | PRIMARY | YES | payment_id |
| products | idx_products_category | NO | category |
| products | PRIMARY | YES | product_id |

---

## 7. Business & Reconciliation SQL Views Execution Test

| View Name | Returned Rows | Status |
| --- | --- | --- |
| vw_cancelled_orders | 30 | PASS |
| vw_category_wise_sales | 9 | PASS |
| vw_city_wise_sales | 9 | PASS |
| vw_daily_revenue | 66 | PASS |
| vw_delivered_vs_returned_orders | 4 | PASS |
| vw_failed_payment_report | 24 | PASS |
| vw_kpi_total_orders | 1 | PASS |
| vw_kpi_total_revenue | 1 | PASS |
| vw_low_stock_high_sales_products | 20 | PASS |
| vw_monthly_revenue | 11 | PASS |
| vw_order_payment_mismatches | 210 | PASS |
| vw_payment_method_summary | 5 | PASS |
| vw_pending_deliveries | 71 | PASS |
| vw_recon_amount_mismatches | 11 | PASS |
| vw_recon_cancelled_marked_delivered | 1 | PASS |
| vw_recon_cancelled_with_success_payment | 2 | PASS |
| vw_recon_orders_without_payments | 14 | PASS |
| vw_recon_orphan_payments | 4 | PASS |
| vw_recon_paid_without_delivery | 13 | PASS |
| vw_recon_summary | 6 | PASS |
| vw_repeat_customers | 49 | PASS |
| vw_sales_website_vs_mobile | 2 | PASS |
| vw_top_10_customers | 10 | PASS |
| vw_top_10_selling_products | 10 | PASS |

---

## 8. Key Verified KPI Snapshot (No Double-Counting)

| Metric | Value |
| --- | --- |
| Total Orders | 210 |
| Website Orders | 115 |
| Mobile Orders | 95 |
| Distinct Known Customers | 51 |
| Gross Valid Order Value (qty > 0) | ₹830,046.00 |
| Net Active Order Value (excl. Cancelled/Returned) | ₹605,793.00 |
| Collected Matched Revenue (Success Payments) | ₹532,890.60 |
| Orphan Unmatched Success Payments | ₹6,396.00 |
| Total Success Payments (All) | ₹539,286.60 |
| Refunded Payment Amount | ₹68,863.00 |
| Flagged Negative Line-Item Amount (ORD0088) | ₹-599.00 |
