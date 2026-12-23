-- ============================================================================
-- ShopSphere E-Commerce Data Integration Platform
-- Member 4 – Order & Executive Business Analysis Queries
-- Database: ShopSphere_Ecommerce_DB (MySQL 8.0+)
--
-- Covers Section 4.A (Order Analysis):
--   1. Total orders
--   2. Website orders
--   3. Mobile application orders
--   4. Source-wise order distribution
--   5. Order status distribution
--   6. Cancelled orders
--   7. Pending orders (Confirmed + Shipped)
--   8. Completed orders (Delivered)
-- ============================================================================

USE ShopSphere_Ecommerce_DB;

-- 1–3. Executive Order KPI Summary (Total, Website, Mobile, Pending, Completed, Cancelled, Returned)
SELECT
    COUNT(*)                                                                  AS total_orders,
    SUM(CASE WHEN source_system = 'Website' THEN 1 ELSE 0 END)                AS website_orders,
    SUM(CASE WHEN source_system = 'Mobile' THEN 1 ELSE 0 END)                 AS mobile_orders,
    SUM(CASE WHEN order_status = 'Delivered' THEN 1 ELSE 0 END)               AS completed_delivered_orders,
    SUM(CASE WHEN order_status IN ('Confirmed', 'Shipped') THEN 1 ELSE 0 END) AS pending_in_progress_orders,
    SUM(CASE WHEN order_status = 'Confirmed' THEN 1 ELSE 0 END)               AS confirmed_orders,
    SUM(CASE WHEN order_status = 'Shipped' THEN 1 ELSE 0 END)                 AS shipped_orders,
    SUM(CASE WHEN order_status = 'Cancelled' THEN 1 ELSE 0 END)               AS cancelled_orders,
    SUM(CASE WHEN order_status = 'Returned' THEN 1 ELSE 0 END)                AS returned_orders,
    COUNT(DISTINCT customer_id)                                               AS distinct_known_customers,
    SUM(CASE WHEN customer_id IS NULL THEN 1 ELSE 0 END)                      AS orders_missing_customer
FROM Orders;

-- 4. Source-wise order distribution with order share %
SELECT
    source_system,
    COUNT(*) AS order_count,
    ROUND(100.0 * COUNT(*) / NULLIF(SUM(COUNT(*)) OVER (), 0), 2) AS order_share_pct,
    SUM(CASE WHEN order_status = 'Delivered' THEN 1 ELSE 0 END) AS delivered_orders,
    SUM(CASE WHEN order_status IN ('Confirmed', 'Shipped') THEN 1 ELSE 0 END) AS pending_orders,
    SUM(CASE WHEN order_status = 'Cancelled' THEN 1 ELSE 0 END) AS cancelled_orders,
    SUM(CASE WHEN order_status = 'Returned' THEN 1 ELSE 0 END) AS returned_orders
FROM Orders
GROUP BY source_system
ORDER BY order_count DESC;

-- 5. Order status distribution with share %
SELECT
    order_status,
    COUNT(*) AS order_count,
    ROUND(100.0 * COUNT(*) / NULLIF(SUM(COUNT(*)) OVER (), 0), 2) AS order_share_pct
FROM Orders
GROUP BY order_status
ORDER BY order_count DESC;

-- 6. Cancelled orders detail (uses Member 3 double-count-free view)
SELECT *
FROM vw_cancelled_orders;

-- 7. Pending / In-progress orders (Confirmed or Shipped)
WITH order_totals AS (
    SELECT
        order_id,
        SUM(CASE WHEN quantity > 0 THEN line_amount ELSE 0 END) AS order_amount
    FROM Order_Items
    GROUP BY order_id
),
payment_totals AS (
    SELECT
        order_id,
        SUM(CASE WHEN payment_status = 'Success' THEN payment_amount ELSE 0 END) AS paid_amount
    FROM Payments
    WHERE order_id IS NOT NULL
    GROUP BY order_id
)
SELECT
    o.order_id,
    o.source_order_id,
    o.source_system,
    o.customer_id,
    COALESCE(c.customer_name, 'Unknown / Missing') AS customer_name,
    o.order_date,
    o.order_status,
    ROUND(COALESCE(ot.order_amount, 0.00), 2) AS order_amount,
    ROUND(COALESCE(pt.paid_amount, 0.00), 2) AS successful_paid_amount
FROM Orders o
LEFT JOIN Customers c ON o.customer_id = c.customer_id
LEFT JOIN order_totals ot ON o.order_id = ot.order_id
LEFT JOIN payment_totals pt ON o.order_id = pt.order_id
WHERE o.order_status IN ('Confirmed', 'Shipped')
ORDER BY o.order_status, o.order_id;

-- 8. Completed (Delivered) orders count & value by channel
WITH order_totals AS (
    SELECT
        order_id,
        SUM(CASE WHEN quantity > 0 THEN line_amount ELSE 0 END) AS order_amount
    FROM Order_Items
    GROUP BY order_id
)
SELECT
    o.source_system,
    COUNT(*) AS completed_orders,
    ROUND(COALESCE(SUM(ot.order_amount), 0.00), 2) AS completed_order_value,
    ROUND(AVG(ot.order_amount), 2) AS avg_completed_order_value
FROM Orders o
LEFT JOIN order_totals ot ON o.order_id = ot.order_id
WHERE o.order_status = 'Delivered'
GROUP BY o.source_system
ORDER BY completed_orders DESC;
