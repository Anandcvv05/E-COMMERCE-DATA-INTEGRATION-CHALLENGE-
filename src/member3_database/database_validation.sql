-- ============================================================================
-- ShopSphere E-Commerce Data Integration Platform
-- Member 3 (Lokeshwar) – SQL Database Validation Checks
-- Target Engine: MySQL 8.0+
-- Database: ShopSphere_Ecommerce_DB
-- ============================================================================

USE ShopSphere_Ecommerce_DB;

-- ----------------------------------------------------------------------------
-- 1–6. Total record counts per table
-- ----------------------------------------------------------------------------
SELECT 'Customers'   AS table_name, COUNT(*) AS record_count FROM Customers
UNION ALL
SELECT 'Products',                  COUNT(*) FROM Products
UNION ALL
SELECT 'Orders',                    COUNT(*) FROM Orders
UNION ALL
SELECT 'Order_Items',               COUNT(*) FROM Order_Items
UNION ALL
SELECT 'Payments',                  COUNT(*) FROM Payments
UNION ALL
SELECT 'Deliveries',                COUNT(*) FROM Deliveries;

-- ----------------------------------------------------------------------------
-- 7. Duplicate primary key checks (expected: 0 rows for every table)
-- ----------------------------------------------------------------------------
SELECT 'Customers.customer_id' AS check_name, COUNT(*) AS duplicate_keys
FROM (SELECT customer_id FROM Customers GROUP BY customer_id HAVING COUNT(*) > 1) d
UNION ALL
SELECT 'Products.product_id', COUNT(*)
FROM (SELECT product_id FROM Products GROUP BY product_id HAVING COUNT(*) > 1) d
UNION ALL
SELECT 'Orders.order_id', COUNT(*)
FROM (SELECT order_id FROM Orders GROUP BY order_id HAVING COUNT(*) > 1) d
UNION ALL
SELECT 'Orders.source_order_id', COUNT(*)
FROM (SELECT source_order_id FROM Orders GROUP BY source_order_id HAVING COUNT(*) > 1) d
UNION ALL
SELECT 'Order_Items.order_item_id', COUNT(*)
FROM (SELECT order_item_id FROM Order_Items GROUP BY order_item_id HAVING COUNT(*) > 1) d
UNION ALL
SELECT 'Payments.payment_id', COUNT(*)
FROM (SELECT payment_id FROM Payments GROUP BY payment_id HAVING COUNT(*) > 1) d
UNION ALL
SELECT 'Deliveries.delivery_id', COUNT(*)
FROM (SELECT delivery_id FROM Deliveries GROUP BY delivery_id HAVING COUNT(*) > 1) d;

-- ----------------------------------------------------------------------------
-- 8. Invalid / missing customer references on Orders
-- ----------------------------------------------------------------------------
SELECT 'Missing customer_id on Orders' AS check_name, COUNT(*) AS issue_count
FROM Orders WHERE customer_id IS NULL
UNION ALL
SELECT 'Non-existent customer_id on Orders (FK violation check)', COUNT(*)
FROM Orders o
LEFT JOIN Customers c ON o.customer_id = c.customer_id
WHERE o.customer_id IS NOT NULL AND c.customer_id IS NULL;

SELECT order_id, source_order_id, source_system, customer_mobile_raw, order_status
FROM Orders
WHERE customer_id IS NULL
ORDER BY order_id;

-- ----------------------------------------------------------------------------
-- 9. Invalid / missing product references on Order_Items
-- ----------------------------------------------------------------------------
SELECT 'Missing/unmapped product_id on Order_Items' AS check_name, COUNT(*) AS issue_count
FROM Order_Items WHERE product_id IS NULL
UNION ALL
SELECT 'Non-existent product_id on Order_Items (FK violation check)', COUNT(*)
FROM Order_Items oi
LEFT JOIN Products p ON oi.product_id = p.product_id
WHERE oi.product_id IS NOT NULL AND p.product_id IS NULL;

SELECT order_item_id, order_id, product_id, source_product_code, quantity, unit_price
FROM Order_Items
WHERE product_id IS NULL
ORDER BY order_item_id;

-- ----------------------------------------------------------------------------
-- 10. Payments without matching orders (orphan payments)
-- ----------------------------------------------------------------------------
SELECT payment_id, order_id, order_reference, payment_date, payment_method, payment_amount, payment_status
FROM Payments
WHERE order_id IS NULL
ORDER BY payment_id;

-- ----------------------------------------------------------------------------
-- 11. Deliveries without matching orders (orphan deliveries)
-- ----------------------------------------------------------------------------
SELECT delivery_id, order_id, order_reference, courier_partner, dispatch_date, delivery_date, delivery_status
FROM Deliveries
WHERE order_id IS NULL
ORDER BY delivery_id;

-- ----------------------------------------------------------------------------
-- 12. Missing important values across all 6 tables
-- ----------------------------------------------------------------------------
SELECT 'Customers.email NULL'               AS field_check, COUNT(*) AS null_count FROM Customers   WHERE email IS NULL
UNION ALL SELECT 'Customers.mobile_number NULL',            COUNT(*) FROM Customers   WHERE mobile_number IS NULL
UNION ALL SELECT 'Customers.city NULL',                     COUNT(*) FROM Customers   WHERE city IS NULL
UNION ALL SELECT 'Customers.registration_date NULL',        COUNT(*) FROM Customers   WHERE registration_date IS NULL
UNION ALL SELECT 'Orders.customer_id NULL',                 COUNT(*) FROM Orders      WHERE customer_id IS NULL
UNION ALL SELECT 'Orders.order_date NULL',                  COUNT(*) FROM Orders      WHERE order_date IS NULL
UNION ALL SELECT 'Order_Items.product_id NULL',             COUNT(*) FROM Order_Items WHERE product_id IS NULL
UNION ALL SELECT 'Order_Items.quantity <= 0',               COUNT(*) FROM Order_Items WHERE quantity <= 0
UNION ALL SELECT 'Order_Items.unit_price <= 0',             COUNT(*) FROM Order_Items WHERE unit_price <= 0
UNION ALL SELECT 'Payments.order_id NULL (Orphan)',         COUNT(*) FROM Payments    WHERE order_id IS NULL
UNION ALL SELECT 'Payments.payment_date NULL',              COUNT(*) FROM Payments    WHERE payment_date IS NULL
UNION ALL SELECT 'Deliveries.order_id NULL (Orphan)',       COUNT(*) FROM Deliveries  WHERE order_id IS NULL
UNION ALL SELECT 'Deliveries.dispatch_date NULL',           COUNT(*) FROM Deliveries  WHERE dispatch_date IS NULL
UNION ALL SELECT 'Deliveries.delivery_date NULL',           COUNT(*) FROM Deliveries  WHERE delivery_date IS NULL;

-- ----------------------------------------------------------------------------
-- 13. Duplicate customer profile check (same mobile or email)
-- ----------------------------------------------------------------------------
SELECT mobile_number, COUNT(*) AS profile_count, GROUP_CONCAT(customer_id ORDER BY customer_id) AS customer_ids
FROM Customers
WHERE mobile_number IS NOT NULL
GROUP BY mobile_number
HAVING COUNT(*) > 1;

SELECT email, COUNT(*) AS profile_count, GROUP_CONCAT(customer_id ORDER BY customer_id) AS customer_ids
FROM Customers
WHERE email IS NOT NULL
GROUP BY email
HAVING COUNT(*) > 1;

-- ----------------------------------------------------------------------------
-- 14. Order vs Payment amount mismatches (aggregated per order to prevent fan-out)
-- ----------------------------------------------------------------------------
WITH order_totals AS (
    SELECT
        order_id,
        SUM(CASE WHEN quantity > 0 THEN line_amount ELSE 0 END) AS order_amount,
        SUM(line_amount) AS raw_line_amount
    FROM Order_Items
    GROUP BY order_id
),
payment_totals AS (
    SELECT
        order_id,
        SUM(CASE WHEN payment_status = 'Success' THEN payment_amount ELSE 0 END) AS successful_payment_amount,
        COUNT(*) AS payment_record_count
    FROM Payments
    WHERE order_id IS NOT NULL
    GROUP BY order_id
)
SELECT
    o.order_id,
    o.source_order_id,
    o.order_status,
    ot.order_amount,
    COALESCE(pt.successful_payment_amount, 0.00) AS successful_payment_amount,
    ROUND(ot.order_amount - COALESCE(pt.successful_payment_amount, 0.00), 2) AS amount_difference,
    CASE
        WHEN pt.order_id IS NULL THEN 'MISSING PAYMENT'
        WHEN pt.successful_payment_amount = 0 THEN 'NO SUCCESSFUL PAYMENT'
        WHEN ABS(ot.order_amount - pt.successful_payment_amount) <= 0.01 THEN 'MATCH'
        ELSE 'MISMATCH'
    END AS reconciliation_status
FROM Orders o
LEFT JOIN order_totals ot ON o.order_id = ot.order_id
LEFT JOIN payment_totals pt ON o.order_id = pt.order_id
WHERE pt.order_id IS NOT NULL
  AND pt.successful_payment_amount > 0
  AND ABS(ot.order_amount - pt.successful_payment_amount) > 0.01
ORDER BY ABS(ot.order_amount - pt.successful_payment_amount) DESC;
