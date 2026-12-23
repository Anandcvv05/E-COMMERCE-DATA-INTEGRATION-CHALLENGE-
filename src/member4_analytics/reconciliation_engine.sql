-- ============================================================================
-- ShopSphere E-Commerce Data Integration Platform
-- Member 4 – Order Reconciliation Engine SQL
-- Database: ShopSphere_Ecommerce_DB (MySQL 8.0+)
--
-- Implements all 6 required reconciliation checks using explicit JOIN /
-- LEFT JOIN anti-join logic, NULL-safe comparisons, zero duplicate issue
-- generation, and full lineage preservation. Nothing is deleted.
-- ============================================================================

USE ShopSphere_Ecommerce_DB;

-- ----------------------------------------------------------------------------
-- ISSUE 1: Orders without payment records (LEFT JOIN anti-join)
-- ----------------------------------------------------------------------------
SELECT
    'ISSUE_1_ORDER_WITHOUT_PAYMENT' AS issue_code,
    'Orders Without Payment Records' AS issue_category,
    o.order_id,
    o.source_order_id,
    NULL AS payment_id,
    NULL AS delivery_id,
    o.source_system,
    o.order_status,
    'NONE' AS payment_status,
    'N/A' AS delivery_status,
    ROUND(COALESCE(ot.order_amount, 0.00), 2) AS order_amount,
    0.00 AS payment_amount,
    ROUND(COALESCE(ot.order_amount, 0.00), 2) AS amount_difference,
    'HIGH' AS severity,
    'UNRECONCILED' AS reconciliation_status,
    CONCAT('Order ', o.source_order_id, ' (', o.order_status, ') has no corresponding payment transaction record.') AS issue_description
FROM Orders o
LEFT JOIN (
    SELECT order_id, SUM(CASE WHEN quantity > 0 THEN line_amount ELSE 0 END) AS order_amount
    FROM Order_Items
    GROUP BY order_id
) ot ON o.order_id = ot.order_id
LEFT JOIN Payments p ON o.order_id = p.order_id
WHERE p.payment_id IS NULL;

-- ----------------------------------------------------------------------------
-- ISSUE 2: Payments without matching orders (orphan payments)
-- ----------------------------------------------------------------------------
SELECT
    'ISSUE_2_ORPHAN_PAYMENT' AS issue_code,
    'Payments Without Matching Orders' AS issue_category,
    NULL AS order_id,
    p.order_reference AS source_order_id,
    p.payment_id,
    NULL AS delivery_id,
    'UNKNOWN' AS source_system,
    'NO ORDER' AS order_status,
    p.payment_status,
    'N/A' AS delivery_status,
    0.00 AS order_amount,
    p.payment_amount,
    ROUND(-p.payment_amount, 2) AS amount_difference,
    'CRITICAL' AS severity,
    'ORPHAN_PAYMENT' AS reconciliation_status,
    CONCAT('Payment ', p.payment_id, ' (', p.payment_method, ', INR ', p.payment_amount, ') references unknown order ', p.order_reference, '.') AS issue_description
FROM Payments p
LEFT JOIN Orders o ON p.order_id = o.order_id
WHERE o.order_id IS NULL;

-- ----------------------------------------------------------------------------
-- ISSUE 3: Order amount and successful payment amount mismatches (diff > 0.01)
-- ----------------------------------------------------------------------------
SELECT
    'ISSUE_3_AMOUNT_MISMATCH' AS issue_code,
    'Order / Payment Amount Mismatches' AS issue_category,
    o.order_id,
    o.source_order_id,
    pt.payment_ids AS payment_id,
    NULL AS delivery_id,
    o.source_system,
    o.order_status,
    'Success' AS payment_status,
    'N/A' AS delivery_status,
    ROUND(COALESCE(ot.order_amount, 0.00), 2) AS order_amount,
    ROUND(pt.successful_paid_amount, 2) AS payment_amount,
    ROUND(COALESCE(ot.order_amount, 0.00) - pt.successful_paid_amount, 2) AS amount_difference,
    CASE WHEN ABS(COALESCE(ot.order_amount, 0.00) - pt.successful_paid_amount) >= 500 THEN 'HIGH' ELSE 'MEDIUM' END AS severity,
    'AMOUNT_MISMATCH' AS reconciliation_status,
    CONCAT(
        'Order ', o.source_order_id, ' valid amount INR ', ROUND(COALESCE(ot.order_amount, 0.00), 2),
        ' vs successful payment INR ', ROUND(pt.successful_paid_amount, 2),
        ' (diff INR ', ROUND(COALESCE(ot.order_amount, 0.00) - pt.successful_paid_amount, 2), ').'
    ) AS issue_description
FROM Orders o
LEFT JOIN (
    SELECT order_id, SUM(CASE WHEN quantity > 0 THEN line_amount ELSE 0 END) AS order_amount
    FROM Order_Items
    GROUP BY order_id
) ot ON o.order_id = ot.order_id
INNER JOIN (
    SELECT
        order_id,
        SUM(payment_amount) AS successful_paid_amount,
        GROUP_CONCAT(payment_id ORDER BY payment_id SEPARATOR ', ') AS payment_ids
    FROM Payments
    WHERE order_id IS NOT NULL
      AND payment_status = 'Success'
    GROUP BY order_id
) pt ON o.order_id = pt.order_id
WHERE ABS(COALESCE(ot.order_amount, 0.00) - pt.successful_paid_amount) > 0.01;

-- ----------------------------------------------------------------------------
-- ISSUE 4: Cancelled orders with successful payments (refund candidates)
-- ----------------------------------------------------------------------------
SELECT
    'ISSUE_4_CANCELLED_PAID' AS issue_code,
    'Cancelled Orders With Successful Payments' AS issue_category,
    o.order_id,
    o.source_order_id,
    p.payment_id,
    NULL AS delivery_id,
    o.source_system,
    o.order_status,
    p.payment_status,
    'N/A' AS delivery_status,
    ROUND(COALESCE(ot.order_amount, 0.00), 2) AS order_amount,
    p.payment_amount,
    ROUND(COALESCE(ot.order_amount, 0.00) - p.payment_amount, 2) AS amount_difference,
    'CRITICAL' AS severity,
    'REFUND_REVIEW_REQUIRED' AS reconciliation_status,
    CONCAT('Cancelled order ', o.source_order_id, ' has successful payment ', p.payment_id, ' (INR ', p.payment_amount, ', ', p.payment_method, ').') AS issue_description
FROM Orders o
INNER JOIN Payments p ON o.order_id = p.order_id
LEFT JOIN (
    SELECT order_id, SUM(CASE WHEN quantity > 0 THEN line_amount ELSE 0 END) AS order_amount
    FROM Order_Items
    GROUP BY order_id
) ot ON o.order_id = ot.order_id
WHERE o.order_status = 'Cancelled'
  AND p.payment_status = 'Success';

-- ----------------------------------------------------------------------------
-- ISSUE 5: Paid orders without delivery records (LEFT JOIN anti-join)
-- ----------------------------------------------------------------------------
SELECT
    'ISSUE_5_PAID_NO_DELIVERY' AS issue_code,
    'Paid Orders Without Delivery Records' AS issue_category,
    o.order_id,
    o.source_order_id,
    pt.payment_ids AS payment_id,
    NULL AS delivery_id,
    o.source_system,
    o.order_status,
    'Success' AS payment_status,
    'MISSING' AS delivery_status,
    ROUND(COALESCE(ot.order_amount, 0.00), 2) AS order_amount,
    ROUND(pt.successful_paid_amount, 2) AS payment_amount,
    0.00 AS amount_difference,
    CASE WHEN o.order_status = 'Cancelled' THEN 'MEDIUM' ELSE 'HIGH' END AS severity,
    'FULFILLMENT_GAP' AS reconciliation_status,
    CONCAT('Paid order ', o.source_order_id, ' (', o.order_status, ', INR ', ROUND(pt.successful_paid_amount, 2), ') has no delivery record.') AS issue_description
FROM Orders o
INNER JOIN (
    SELECT
        order_id,
        SUM(payment_amount) AS successful_paid_amount,
        GROUP_CONCAT(payment_id ORDER BY payment_id SEPARATOR ', ') AS payment_ids
    FROM Payments
    WHERE order_id IS NOT NULL
      AND payment_status = 'Success'
    GROUP BY order_id
    HAVING SUM(payment_amount) > 0
) pt ON o.order_id = pt.order_id
LEFT JOIN (
    SELECT order_id, SUM(CASE WHEN quantity > 0 THEN line_amount ELSE 0 END) AS order_amount
    FROM Order_Items
    GROUP BY order_id
) ot ON o.order_id = ot.order_id
LEFT JOIN Deliveries d ON o.order_id = d.order_id
WHERE d.delivery_id IS NULL;

-- ----------------------------------------------------------------------------
-- ISSUE 6: Cancelled orders marked as Delivered in Deliveries
-- ----------------------------------------------------------------------------
SELECT
    'ISSUE_6_CANCELLED_DELIVERED' AS issue_code,
    'Cancelled Orders Marked As Delivered' AS issue_category,
    o.order_id,
    o.source_order_id,
    NULL AS payment_id,
    d.delivery_id,
    o.source_system,
    o.order_status,
    'N/A' AS payment_status,
    d.delivery_status,
    ROUND(COALESCE(ot.order_amount, 0.00), 2) AS order_amount,
    0.00 AS payment_amount,
    0.00 AS amount_difference,
    'CRITICAL' AS severity,
    'STATUS_CONFLICT' AS reconciliation_status,
    CONCAT('Cancelled order ', o.source_order_id, ' is marked Delivered in delivery ', d.delivery_id, ' (', d.courier_partner, ').') AS issue_description
FROM Orders o
INNER JOIN Deliveries d ON o.order_id = d.order_id
LEFT JOIN (
    SELECT order_id, SUM(CASE WHEN quantity > 0 THEN line_amount ELSE 0 END) AS order_amount
    FROM Order_Items
    GROUP BY order_id
) ot ON o.order_id = ot.order_id
WHERE o.order_status = 'Cancelled'
  AND d.delivery_status = 'Delivered';
