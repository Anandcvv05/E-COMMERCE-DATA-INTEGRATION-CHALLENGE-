# ShopSphere Business Intelligence Report

- **Generated:** `2026-12-23 18:00:10`
- **Data Source:** Live MySQL 8.0.46 (`shopsphere_ecommerce_db`)
- **Prepared By:** Member 4 – Data Analyst
- **Revenue Integrity:** All order-level revenue metrics pre-aggregate `Order_Items` and `Payments` separately to prevent double-counting.

---

## 1. Executive Summary

ShopSphere processed **210 unique integrated orders** across Website and Mobile channels from **51 distinct known customers** (60 total customer profiles in master data, including 5 duplicate profile pairs preserved for audit). Gross valid order value (positive quantities only) totals **INR 830,046.00**, while net active order value (excluding Cancelled and Returned orders) is **INR 605,793.00**.

On the cash-collection side, **matched successful payments total INR 532,890.60** (plus **INR 6,396.00** in 4 orphan `Success` payments referencing unknown orders = **INR 539,286.60** total). The reconciliation engine flagged **45 total exception records across 37 unique orders** (plus 4 orphan payments) requiring operational and finance follow-up.

> **Data Coverage Transparency:** Out of **210** orders, **137 orders have NULL `order_date`** (originating in Member 2's mixed-date parsing step). Daily, monthly, and yearly time-series analyses explicitly retain an `'Unknown (Missing Date)'` bucket rather than fabricating or dropping records.

---

## 2. Total Order Analysis

- **Total Orders:** 210 (115 Website, 95 Mobile)
- **Completed (`Delivered`):** 85
- **Pending / In Progress (`Confirmed` + `Shipped`):** 80 (31 Confirmed, 49 Shipped)
- **Cancelled:** 30 | **Returned:** 15
- **Orders Missing `customer_id`:** 5 (preserved for audit)

| order_status | order_count | order_share_pct |
| --- | --- | --- |
| Delivered | 85 | 40.48 |
| Shipped | 49 | 23.33 |
| Confirmed | 31 | 14.76 |
| Cancelled | 30 | 14.29 |
| Returned | 15 | 7.14 |

---

## 3. Revenue Analysis

| Metric | Value | Notes |
| --- | --- | --- |
| Gross Valid Order Value (`qty > 0`) | **INR 830,046.00** | All 210 orders; excludes `ORD0088` negative line item |
| Net Active Order Value | **INR 605,793.00** | Excludes `Cancelled` and `Returned` orders |
| Gross Average Order Value (AOV) | **INR 3,952.60** | Gross value / 210 orders |
| Active Average Order Value (AOV) | **INR 3,671.47** | Net active value / active orders |
| Matched Successful Payment Revenue | **INR 532,890.60** | `payment_status = 'Success'` linked to valid orders |
| Orphan Unmatched Success Payments | **INR 6,396.00** | 4 UPI payments (`WEB9991`–`WEB9994`) |
| Total Success Payments (All) | **INR 539,286.60** | Matched + orphan |
| Refunded Payment Amount | **INR 68,863.00** | Matched `payment_status = 'Refunded'` |
| Flagged Negative Line-Item Amount | **INR -599.00** | `ORD0088` (`quantity = -1`, `unit_price = 599.00`) |

### Yearly Coverage Summary
| order_year | total_orders | gross_order_value | collected_matched_revenue |
| --- | --- | --- | --- |
| 2026 | 73 | 337,524.00 | 193,017.10 |
| Unknown (Missing Date) | 137 | 492,522.00 | 339,873.50 |

> **Why Yearly Comparison Is Insufficient:** Only a single calendar year of dated orders exists (and 137 of 210 orders lack `order_date`), so year-over-year (YoY) growth cannot be calculated from this dataset.

### Monthly Revenue Trend
| order_month | total_orders | gross_order_value | net_active_order_value | collected_revenue |
| --- | --- | --- | --- | --- |
| 2026-01 | 3 | 8,395.00 | 6,598.00 | 1,598.00 |
| 2026-02 | 2 | 5,997.00 | 998.00 | 5,997.00 |
| 2026-03 | 1 | 5,697.00 | 5,697.00 | 5,697.00 |
| 2026-05 | 2 | 23,992.00 | 3,996.00 | 3,996.00 |
| 2026-06 | 2 | 9,294.00 | 9,294.00 | 9,294.00 |
| 2026-07 | 11 | 34,375.00 | 12,486.00 | 6,692.00 |
| 2026-08 | 12 | 74,169.00 | 68,472.00 | 70,872.00 |
| 2026-09 | 14 | 64,363.00 | 61,864.00 | 33,177.00 |
| 2026-10 | 8 | 28,180.00 | 23,386.00 | 14,491.00 |
| 2026-11 | 18 | 83,062.00 | 44,569.00 | 41,203.10 |
| Unknown (Missing Date) | 137 | 492,522.00 | 368,433.00 | 339,873.50 |

---

## 4. Website vs Mobile Comparison

| source_system | total_orders | active_orders | total_units_sold | gross_order_value | net_active_order_value | collected_revenue | avg_order_value | gross_value_share_pct |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Website | 115 | 89.00 | 264.00 | 567,938.00 | 399,449.00 | 348,279.80 | 4,938.59 | 68.42 |
| Mobile | 95 | 76.00 | 192.00 | 262,108.00 | 206,344.00 | 184,610.80 | 2,759.03 | 31.58 |

- **Website** drives **68.42%** of gross order value (INR 567,938.00) with an AOV of **INR 4,938.59** across **115 orders**.
- **Mobile** drives **31.58%** of gross order value (INR 262,108.00) with an AOV of **INR 2,759.03** across **95 orders**.
- **Insight:** Website orders carry a substantially higher average basket size than Mobile orders, suggesting opportunities to optimize mobile cross-selling and higher-ticket product discovery.

---

## 5. Product Performance

- **#1 Product by Revenue:** **Wireless Bluetooth Headphones** (`PROD101`) — **INR 119,952.00** (48 units).
- **#1 Category:** **Electronics** — **INR 264,908.00** (**31.91%** share).
- **Products Flagged Critical / High-Demand Low Stock:** **8** products (see table below).

### Top 10 Products by Revenue
| product_id | product_name | category | brand | order_count | units_sold | total_sales_value | net_active_sales_value |
| --- | --- | --- | --- | --- | --- | --- | --- |
| PROD101 | Wireless Bluetooth Headphones | Electronics | SoundCore | 24 | 48.00 | 119,952.00 | 89,964.00 |
| PROD113 | Waterproof Laptop Backpack | Accessories | PackSmart | 24 | 51.00 | 112,149.00 | 85,761.00 |
| PROD120 | Adjustable Dumbbell Set | Sports | IronCore | 6 | 15.00 | 82,485.00 | 43,992.00 |
| PROD102 | Smart Fitness Watch | Electronics | FitPulse | 6 | 16.00 | 79,984.00 | 19,996.00 |
| PROD107 | Running Sports Shoes | Footwear | StridePro | 6 | 15.00 | 49,485.00 | 46,186.00 |
| PROD103 | Mechanical Gaming Keyboard | Electronics | KeyForge | 6 | 13.00 | 45,487.00 | 34,990.00 |
| PROD108 | Leather Casual Loafers | Footwear | WalkCraft | 6 | 16.00 | 44,784.00 | 33,588.00 |
| PROD109 | Stainless Steel Water Bottle | Home & Kitchen | HydroPure | 24 | 49.00 | 39,151.00 | 33,558.00 |
| PROD106 | Slim Fit Denim Jeans | Fashion | DenimCo | 6 | 17.00 | 33,485.00 | 22,091.00 |
| PROD105 | Cotton Crew Neck T-Shirt | Fashion | UrbanWear | 24 | 54.00 | 32,346.00 | 27,554.00 |

### Category-wise Sales
| category | total_orders | total_units_sold | gross_sales_value | net_active_sales_value | sales_share_pct |
| --- | --- | --- | --- | --- | --- |
| Electronics | 42 | 92.00 | 264,908.00 | 160,538.00 | 31.91 |
| Accessories | 35 | 78.00 | 141,522.00 | 108,740.00 | 17.05 |
| Sports | 12 | 29.00 | 102,071.00 | 63,578.00 | 12.30 |
| Footwear | 12 | 31.00 | 94,269.00 | 79,774.00 | 11.36 |
| Home & Kitchen | 35 | 70.00 | 85,630.00 | 75,540.00 | 10.32 |
| Fashion | 30 | 71.00 | 65,831.00 | 49,645.00 | 7.93 |
| Beauty | 30 | 53.00 | 34,647.00 | 29,055.00 | 4.17 |
| Grocery | 11 | 26.00 | 20,774.00 | 18,529.00 | 2.50 |
| Unmapped / Invalid Product | 2 | 6.00 | 20,394.00 | 20,394.00 | 2.46 |

### Top 10 Brands by Revenue
| brand | order_count | units_sold | gross_revenue | revenue_share_pct |
| --- | --- | --- | --- | --- |
| SoundCore | 24 | 48.00 | 119,952.00 | 14.45 |
| PackSmart | 24 | 51.00 | 112,149.00 | 13.51 |
| IronCore | 6 | 15.00 | 82,485.00 | 9.94 |
| FitPulse | 6 | 16.00 | 79,984.00 | 9.64 |
| StridePro | 6 | 15.00 | 49,485.00 | 5.96 |
| KeyForge | 6 | 13.00 | 45,487.00 | 5.48 |
| WalkCraft | 6 | 16.00 | 44,784.00 | 5.40 |
| HydroPure | 24 | 49.00 | 39,151.00 | 4.72 |
| DenimCo | 6 | 17.00 | 33,485.00 | 4.03 |
| UrbanWear | 24 | 54.00 | 32,346.00 | 3.90 |

### Low-Stock & Restock Priority Products
| product_id | product_name | category | brand | stock_quantity | total_units_sold | total_sales_value | stock_alert_status |
| --- | --- | --- | --- | --- | --- | --- | --- |
| PROD111 | Electric Kettle 1.5L | Home & Kitchen | BrewEase | 5 | 15.00 | 22,485.00 | CRITICAL RESTOCK |
| PROD120 | Adjustable Dumbbell Set | Sports | IronCore | 7 | 15.00 | 82,485.00 | CRITICAL RESTOCK |
| PROD102 | Smart Fitness Watch | Electronics | FitPulse | 8 | 16.00 | 79,984.00 | CRITICAL RESTOCK |
| PROD105 | Cotton Crew Neck T-Shirt | Fashion | UrbanWear | 10 | 54.00 | 32,346.00 | CRITICAL RESTOCK |
| PROD107 | Running Sports Shoes | Footwear | StridePro | 12 | 15.00 | 49,485.00 | HIGH DEMAND - LOW STOCK |
| PROD117 | Vitamin C Face Serum | Beauty | GlowLab | 14 | 41.00 | 28,659.00 | HIGH DEMAND - LOW STOCK |
| PROD101 | Wireless Bluetooth Headphones | Electronics | SoundCore | 15 | 48.00 | 119,952.00 | HIGH DEMAND - LOW STOCK |
| PROD119 | Yoga Mat Anti-Slip 6mm | Sports | ZenFlex | 18 | 14.00 | 19,586.00 | HIGH DEMAND - LOW STOCK |

---

## 6. Customer Analysis

- **Customer Master Profiles:** 60 (54 distinct non-NULL emails due to 5 preserved duplicate profiles).
- **Customers With Orders:** 51 | **Customers Without Orders:** 9.
- **Repeat Customers (`> 1` order):** **49** customers.
- **Top Customer:** **Nikhil Sharma** (`CUST042`) — **INR 43,491.00** across **3** orders.
- **Top City:** **Delhi** — **INR 162,636.00** across **25** orders.

### Customer Segments (One-Time vs Returning vs Inactive)
| segment | customer_count | total_orders | total_purchase_value |
| --- | --- | --- | --- |
| Returning (Repeat > 1 Order) | 49 | 203.00 | 813,458.00 |
| One-Time (Single Order) | 2 | 2.00 | 5,296.00 |
| No Orders (Inactive) | 9 | 0.00 | 0.00 |

### Top 10 Customers by Purchase Value
| customer_id | customer_name | city | total_orders | total_purchase_value | total_paid_amount |
| --- | --- | --- | --- | --- | --- |
| CUST042 | Nikhil Sharma | Delhi | 3 | 43,491.00 | 21,495.00 |
| CUST026 | Siddharth Singh | Delhi | 11 | 38,873.00 | 23,586.20 |
| CUST011 | Divya Singh | Hyderabad | 11 | 38,074.00 | 25,735.10 |
| CUST016 | Vikram Iyer | Bengaluru | 11 | 34,676.00 | 23,985.00 |
| CUST006 | Varun Sharma | Kolkata | 11 | 33,982.00 | 26,226.10 |
| CUST046 | Karan Iyer | Kolkata | 10 | 33,475.00 | 30,707.30 |
| CUST036 | Manish Sharma | Chennai | 12 | 32,975.00 | 20,363.10 |
| CUST041 | Kavya Singh | Mumbai | 10 | 30,781.00 | 30,781.00 |
| CUST021 | Isha Sharma | Pune | 12 | 30,076.00 | 18,985.00 |
| CUST001 | Priya Iyer | Mumbai | 8 | 29,084.00 | 20,788.00 |

### City-wise Sales
| city | unique_customers | total_orders | gross_order_value | net_active_order_value | collected_revenue |
| --- | --- | --- | --- | --- | --- |
| Delhi | 7 | 25 | 162,636.00 | 74,462.00 | 75,168.20 |
| Kolkata | 6 | 31 | 107,540.00 | 91,050.00 | 84,322.50 |
| Bengaluru | 6 | 22 | 104,847.00 | 76,358.00 | 71,862.00 |
| Chennai | 6 | 23 | 101,047.00 | 82,155.00 | 57,049.10 |
| Hyderabad | 7 | 30 | 99,780.00 | 79,892.00 | 62,885.50 |
| Mumbai | 6 | 27 | 89,303.00 | 51,818.00 | 60,212.00 |
| Ahmedabad | 6 | 22 | 81,201.00 | 76,109.00 | 56,946.10 |
| Pune | 6 | 23 | 65,806.00 | 56,063.00 | 46,719.00 |
| Unknown / Missing City | 1 | 7 | 17,886.00 | 17,886.00 | 17,726.20 |

---

## 7. Payment Analysis

| payment_method | total_transactions | total_attempted_amount | success_count | success_amount | failed_count | failed_amount | refunded_count | refunded_amount | pending_count | pending_amount | success_rate_pct |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| UPI | 38 | 157,768.40 | 31.00 | 126,614.30 | 6.00 | 19,958.10 | 1.00 | 11,196.00 | 0.00 | 0.00 | 81.58 |
| Net Banking | 47 | 159,334.30 | 40.00 | 126,450.30 | 3.00 | 15,093.00 | 4.00 | 17,791.00 | 0.00 | 0.00 | 85.11 |
| Debit Card | 43 | 181,660.00 | 33.00 | 124,582.00 | 6.00 | 40,488.00 | 4.00 | 16,590.00 | 0.00 | 0.00 | 76.74 |
| Credit Card | 39 | 137,722.40 | 31.00 | 102,138.40 | 6.00 | 20,689.00 | 2.00 | 14,895.00 | 0.00 | 0.00 | 79.49 |
| Cash on Delivery | 33 | 127,353.60 | 13.00 | 59,501.60 | 3.00 | 8,296.00 | 5.00 | 8,391.00 | 12.00 | 51,165.00 | 39.39 |

### Payment Status Distribution
| payment_status | transaction_count | tx_share_pct | total_amount |
| --- | --- | --- | --- |
| Success | 148 | 74.00 | 539,286.60 |
| Failed | 24 | 12.00 | 104,524.10 |
| Refunded | 16 | 8.00 | 68,863.00 |
| Pending | 12 | 6.00 | 51,165.00 |

---

## 8. Delivery Analysis

| delivery_status | delivery_count | delivery_share_pct |
| --- | --- | --- |
| Delivered | 80 | 42.33 |
| In Transit | 42 | 22.22 |
| Pending | 29 | 15.34 |
| Cancelled | 26 | 13.76 |
| Returned | 12 | 6.35 |

### Courier Partner Performance
| courier_partner | total_shipments | delivered_count | in_transit_count | pending_count | returned_count | cancelled_count | delivery_success_rate_pct | return_rate_pct | valid_transit_samples | avg_transit_days |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Delhivery | 34 | 19.00 | 6.00 | 5.00 | 1.00 | 3.00 | 55.88 | 2.94 | 3.00 | 3.33 |
| Xpressbees | 38 | 20.00 | 7.00 | 4.00 | 2.00 | 5.00 | 52.63 | 5.26 | 5.00 | 3.00 |
| BlueDart | 39 | 15.00 | 7.00 | 6.00 | 2.00 | 9.00 | 38.46 | 5.13 | 2.00 | 4.50 |
| Ecom Express | 46 | 16.00 | 13.00 | 7.00 | 5.00 | 5.00 | 34.78 | 10.87 | 4.00 | 3.75 |
| DTDC | 32 | 10.00 | 9.00 | 7.00 | 2.00 | 4.00 | 31.25 | 6.25 | 3.00 | 3.00 |

> **Transit-Time Caveat:** Average transit days (`avg_transit_days`) are calculated strictly over shipments with valid non-NULL `dispatch_date` and `delivery_date`; sample counts are explicitly shown in `valid_transit_samples`.

---

## 9. Reconciliation Findings (All 6 Checks)

| metric | count |
| --- | --- |
| Total Orders Checked | 210 |
| Total Payments Checked | 200 |
| Total Deliveries Checked | 189 |
| Orders Without Payment Records | 14 |
| Payments Without Matching Orders | 4 |
| Order / Payment Amount Mismatches | 11 |
| Cancelled Orders With Successful Payments | 2 |
| Paid Orders Without Delivery Records | 13 |
| Cancelled Orders Marked As Delivered | 1 |
| Total Reconciliation Issues (All 6 Checks) | 45 |
| Unique Orders With >= 1 Issue | 37 |

Full line-item issue export: [reconciliation_report.csv](reconciliation_report.csv)

---

## 10. Important Business Observations

1. **Strong Revenue Gap Between Order Value & Collected Cash:** Gross valid order value (INR 830,046.00) exceeds matched successful payments (INR 532,890.60) due to Cancelled/Returned orders, Failed/Pending payments, 14 unpaid orders, and 10 orders showing 10% payment shortfalls.
2. **Critical Exception — `ORD0010` (`WEB1010`):** Simultaneously appears as **Cancelled**, **Paid (`Success`, INR 1,499.00)**, and **Delivered (`DEL4009`, Delhivery)** — indicating a cross-system status sync failure.
3. **Negative Quantity Anomaly (`ORD0088` / `WEB1088`):** Order item records `quantity = -1` (INR -599.00), while payment succeeded for **INR 1,797.00** (exact price of 3 units × INR 599.00), pointing to a source sign/quantity corruption bug.
4. **Unreconciled Orphan Payments:** 4 UPI transactions (`PAY3197`–`PAY3200`, INR 1,599.00 each = **INR 6,396.00**) succeeded without any matching order record in `Orders`.
5. **Channel AOV Disparity:** Website orders generate **68.42%** of gross order value despite only **54.76%** of order count.

---

## 11. Recommendations for Management

1. **Immediate Refund & Dispute Audit:** Review `ORD0010` (paid + cancelled + delivered), `ORD0150` (cancelled + paid INR 4,998.00), and the 4 orphan UPI payments (INR 6,396.00) within 48 hours.
2. **Fix Upstream Date & Quantity Ingestion:** Update Member 2's cleaning script to parse mixed date formats (`format='mixed'`) and strip leading `0` on 11-digit mobiles, then re-run Member 3's idempotent `load_data.py` to recover full time-series visibility.
3. **Fulfillment SLA Monitoring:** Investigate the **13 paid orders without delivery records** and confirm whether `ORD0088` reflects a 3-unit order requiring quantity correction.
4. **Inventory Replenishment:** Prioritize restocking products flagged `CRITICAL RESTOCK` and `HIGH DEMAND - LOW STOCK` in `low_stock_products.csv`.
5. **Boost Mobile Basket Size & Payment Success:** Improve mobile checkout recommendations for higher-AOV categories and investigate payment gateway retries for Failed transactions.
