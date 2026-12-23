-- ============================================================================
-- ShopSphere E-Commerce Data Integration Platform
-- Member 3 (Lokeshwar) – Standalone Order Reconciliation Queries for Member 4
-- Target Engine: MySQL 8.0+
-- Database: ShopSphere_Ecommerce_DB
--
-- All discrepancies are preserved in the database as reportable business
-- issues rather than deleted. Run these directly in MySQL Workbench, DBeaver,
-- Power BI, or Python/Pandas.
-- ============================================================================

USE ShopSphere_Ecommerce_DB;

-- 1. Executive summary of all 6 reconciliation exception categories
SELECT * FROM vw_recon_summary;

-- 2. Orders without any payment record
SELECT * FROM vw_recon_orders_without_payments;

-- 3. Payments without matching orders (orphan payments, e.g., WEB9991–WEB9994)
SELECT * FROM vw_recon_orphan_payments;

-- 4. Order vs successful payment amount mismatches (diff > 0.01)
SELECT * FROM vw_recon_amount_mismatches;

-- 5. Cancelled orders with successful payments (refund candidates!)
SELECT * FROM vw_recon_cancelled_with_success_payment;

-- 6. Paid orders without any delivery record (fulfillment gap!)
SELECT * FROM vw_recon_paid_without_delivery;

-- 7. Cancelled orders marked as Delivered (logistics/status conflict!)
SELECT * FROM vw_recon_cancelled_marked_delivered;

-- 8. Additional Data-Quality Exceptions Preserved for Audit
--    (a) Orders missing customer_id
SELECT order_id, source_order_id, source_system, customer_mobile_raw, order_status
FROM Orders
WHERE customer_id IS NULL;

--    (b) Order items with invalid / unmapped source product codes
SELECT order_item_id, order_id, product_id, source_product_code, quantity, unit_price
FROM Order_Items
WHERE product_id IS NULL;

--    (c) Order items with non-positive quantities (e.g., negative quantity)
SELECT order_item_id, order_id, product_id, source_product_code, quantity, unit_price, line_amount
FROM Order_Items
WHERE quantity <= 0;
