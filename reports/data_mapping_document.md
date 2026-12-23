# Data Mapping Document (Stage 02)

**Prepared by:** Member 1 – Tanya (Data Integration Engineer)  
**Output Dataset:** `data/integrated/unified_orders.csv`  
**Product Crosswalk:** `data/mapping/product_id_mapping.csv`

## 1. Unified Orders Schema Mapping

| Target Column (`unified_orders.csv`) | Website Source (`website_orders.csv`) | Mobile Source (`mobile_orders.csv`) | Transformation / Mapping Rule |
|---|---|---|---|
| `unified_order_id` | Generated (`ORD0001`–`ORD0120`) | Generated (`ORD0121`–`ORD0220`) | Sequential surrogate order ID across both channels |
| `source_order_id` | `website_order_id` | `mobile_order_id` | Retained verbatim for lineage and payment/delivery `order_reference` joins |
| `source_system` | Constant `"Website"` | Constant `"Mobile"` | Added channel indicator column |
| `customer_id` | `customer_id` | Looked up via `customer_mobile` | Normalize `customer_mobile` to trailing 10 digits and match against `customer_master.csv` |
| `customer_mobile_raw` | `""` (empty) | `customer_mobile` | Retained raw mobile string for audit/Member 2 validation |
| `product_id` | `product_id` | Mapped from `item_code` | Crosswalked via `data/mapping/product_id_mapping.csv` (`ITEM501` -> `PROD101`, etc.); unmapped codes left blank |
| `source_product_code` | `product_id` | `item_code` | Original source product/item identifier retained for lineage |
| `order_date` | `order_date` | `purchase_date` | Combined raw date string (format standardization deferred to Member 2) |
| `quantity` | `quantity` | `item_quantity` | Combined raw quantity string (numeric/negative validation deferred to Member 2) |
| `unit_price` | `unit_price` | `selling_price` | Combined raw price string (currency symbol stripping deferred to Member 2) |
| `order_status` | `order_status` | `status` | Combined order status |

## 2. Entity & Foreign Key Relationships Across All 6 Sources

| Relationship | Left Dataset & Key | Right Dataset & Key | Notes |
|---|---|---|---|
| Orders -> Customers | `unified_orders.customer_id` | `customer_master.customer_id` | Mobile orders matched via normalized 10-digit mobile; 2 website & 3 mobile orders have blank/unmatched customer references |
| Orders -> Products | `unified_orders.product_id` | `product_master.product_id` | Mobile `item_code` mapped via `product_id_mapping.csv`; `PROD999` (website) and `ITEM999` (mobile) are invalid/unmapped |
| Payments -> Orders | `payment_transactions.order_reference` | `unified_orders.source_order_id` | `order_reference` uses `WEB*` / `MOB*` IDs; includes orphan payments (`WEB999*`) and missing order payments |
| Deliveries -> Orders | `delivery_information.order_reference` | `unified_orders.source_order_id` | `order_reference` uses `WEB*` / `MOB*` IDs; some orders have no delivery record |

## 3. Acceptance Test Alignment (Member 1 Scope)

- **Test Case 01 (Customer Matching):** Mobile orders are matched to `customer_master.csv` using normalized 10-digit mobile numbers (`normalize_mobile_10`), linking mobile purchases to existing website `customer_id`s without merging distinct customers.
- **Test Case 02 (Product Mapping):** `data/mapping/product_id_mapping.csv` maps `ITEM501`..`ITEM520` to `PROD101`..`PROD120`, consolidating website and mobile product references into `product_id`.
