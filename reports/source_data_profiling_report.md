# Source Data Profiling Report (Stage 01)

**Prepared by:** Member 1 – Tanya (Data Integration Engineer)  
**Source Directory:** `data/raw/`

## 1. Dataset Overview

| Source Dataset | File | Records | Columns | Primary/Business Key | Exact Duplicate Rows | Duplicate Key Records |
|---|---|---:|---:|---|---:|---:|
| Source 01 - Website Orders | `website_orders.csv` | 120 | 7 | `website_order_id` | 5 | 5 |
| Source 02 - Mobile Application Orders | `mobile_orders.csv` | 100 | 7 | `mobile_order_id` | 5 | 5 |
| Source 03 - Customer Master | `customer_master.csv` | 60 | 6 | `customer_id` | 0 | 0 |
| Source 04 - Product Master | `product_master.csv` | 20 | 6 | `product_id` | 0 | 0 |
| Source 05 - Payment Transactions | `payment_transactions.csv` | 200 | 6 | `payment_id` | 0 | 0 |
| Source 06 - Delivery Information | `delivery_information.csv` | 189 | 6 | `delivery_id` | 0 | 0 |

## 2. Column-Level Schema, Data Types & Missing Value Profile

### Source 01 - Website Orders (`website_orders.csv`)

| Column | Inferred Type | Missing Count | Missing % | Unique Non-Empty |
|---|---|---:|---:|---:|
| `website_order_id` | string (text) | 0 | 0.00% | 115 |
| `customer_id` | string (text) | 2 | 1.67% | 50 |
| `product_id` | string (text) | 0 | 0.00% | 21 |
| `order_date` | date (mixed formats) | 0 | 0.00% | 104 |
| `quantity` | integer | 0 | 0.00% | 5 |
| `unit_price` | string (text) | 0 | 0.00% | 23 |
| `order_status` | string (text) | 0 | 0.00% | 5 |

- **Observation:** Rows with formatted currency strings in `unit_price`: 2

### Source 02 - Mobile Application Orders (`mobile_orders.csv`)

| Column | Inferred Type | Missing Count | Missing % | Unique Non-Empty |
|---|---|---:|---:|---:|
| `mobile_order_id` | string (text) | 0 | 0.00% | 95 |
| `customer_mobile` | string (text) | 2 | 2.00% | 55 |
| `item_code` | string (text) | 0 | 0.00% | 6 |
| `purchase_date` | date (mixed formats) | 0 | 0.00% | 89 |
| `item_quantity` | integer | 0 | 0.00% | 3 |
| `selling_price` | string (text) | 0 | 0.00% | 7 |
| `status` | string (text) | 0 | 0.00% | 5 |

- **Observation:** Rows with formatted currency strings in `selling_price`: 2

### Source 03 - Customer Master (`customer_master.csv`)

| Column | Inferred Type | Missing Count | Missing % | Unique Non-Empty |
|---|---|---:|---:|---:|
| `customer_id` | string (text) | 0 | 0.00% | 60 |
| `customer_name` | string (text) | 0 | 0.00% | 55 |
| `email` | string (text) | 1 | 1.67% | 54 |
| `mobile_number` | string (text) | 0 | 0.00% | 57 |
| `city` | string (text) | 1 | 1.67% | 8 |
| `registration_date` | date (mixed formats) | 0 | 0.00% | 55 |

- **Observation:** Customers sharing normalized 10-digit mobile number: 5 distinct numbers

### Source 04 - Product Master (`product_master.csv`)

| Column | Inferred Type | Missing Count | Missing % | Unique Non-Empty |
|---|---|---:|---:|---:|
| `product_id` | string (text) | 0 | 0.00% | 20 |
| `product_name` | string (text) | 0 | 0.00% | 20 |
| `category` | string (text) | 0 | 0.00% | 8 |
| `brand` | string (text) | 0 | 0.00% | 20 |
| `unit_price` | numeric (decimal) | 0 | 0.00% | 20 |
| `stock_quantity` | integer | 0 | 0.00% | 20 |

### Source 05 - Payment Transactions (`payment_transactions.csv`)

| Column | Inferred Type | Missing Count | Missing % | Unique Non-Empty |
|---|---|---:|---:|---:|
| `payment_id` | string (text) | 0 | 0.00% | 200 |
| `order_reference` | string (text) | 0 | 0.00% | 200 |
| `payment_date` | date (mixed formats) | 0 | 0.00% | 166 |
| `payment_method` | string (text) | 0 | 0.00% | 5 |
| `payment_amount` | numeric (decimal) | 0 | 0.00% | 81 |
| `payment_status` | string (text) | 0 | 0.00% | 4 |

### Source 06 - Delivery Information (`delivery_information.csv`)

| Column | Inferred Type | Missing Count | Missing % | Unique Non-Empty |
|---|---|---:|---:|---:|
| `delivery_id` | string (text) | 0 | 0.00% | 189 |
| `order_reference` | string (text) | 0 | 0.00% | 189 |
| `courier_partner` | string (text) | 0 | 0.00% | 5 |
| `dispatch_date` | date (mixed formats) | 0 | 0.00% | 157 |
| `delivery_date` | date (mixed formats) | 97 | 51.32% | 89 |
| `delivery_status` | string (text) | 0 | 0.00% | 5 |

## 3. Website vs. Mobile Order Structure Comparison

| Unified Concept | Website Orders (`website_orders.csv`) | Mobile Orders (`mobile_orders.csv`) | Integration Mapping Strategy |
|---|---|---|---|
| Order Identifier | `website_order_id` (`WEB1001`...) | `mobile_order_id` (`MOB2001`...) | Generate `unified_order_id` (`ORD0001`...) and retain `source_order_id` |
| Customer Reference | `customer_id` (`CUST001`...) | `customer_mobile` (varied formats) | Normalize mobile number to 10 digits and match against `customer_master.csv` |
| Product Reference | `product_id` (`PROD101`...) | `item_code` (`ITEM501`...) | Map `item_code` to `product_id` using `data/mapping/product_id_mapping.csv` |
| Order Date | `order_date` (mixed formats) | `purchase_date` (mixed formats) | Combine into `order_date_raw` (standardization handled by Member 2) |
| Quantity | `quantity` | `item_quantity` | Combine into `quantity_raw` |
| Unit Price | `unit_price` | `selling_price` | Combine into `unit_price_raw` |
| Order Status | `order_status` | `status` | Combine into `order_status` |
| Source Channel | *(implicit)* | *(implicit)* | Add `source_system` (`Website` / `Mobile`) |

## 4. Key Data Quality Findings Handed Over to Member 2

1. **Duplicate Records:** Exact duplicate order rows exist in both `website_orders.csv` and `mobile_orders.csv`, and duplicate customer profiles exist in `customer_master.csv` under different `customer_id` values.
2. **Mixed Date Formats:** Dates across all transactional tables use mixed formats (`YYYY-MM-DD`, `DD/MM/YYYY`, `DD-MM-YYYY`, `MM/DD/YYYY`).
3. **Numeric Formatting:** Some price values contain currency symbols/commas (`₹`, `,`), and an invalid negative quantity (`-1`) is present in `website_orders.csv`.
4. **Missing & Invalid References:** Some orders have missing `customer_id`/`customer_mobile`, unmatched mobile numbers, or invalid product codes (`PROD999`, `ITEM999`).
5. **Payment & Delivery Gaps:** Some orders lack payment or delivery rows, while `payment_transactions.csv` contains orphan `order_reference` values and mismatched amounts.
