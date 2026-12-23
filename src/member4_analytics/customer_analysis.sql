-- ============================================================================
-- ShopSphere E-Commerce Data Integration Platform
-- Member 4 – Customer Analysis Queries (Zero Double-Counting)
-- Database: ShopSphere_Ecommerce_DB (MySQL 8.0+)
--
-- Covers Section 4.D (Customer Analysis):
--   1. Top 10 customers by purchase value
--   2. Total customers (master, ordering, non-ordering, duplicate-profile audit)
--   3. City-wise customers
--   4. City-wise sales
--   5. Repeat customers (> 1 order)
--   6. New (one-time) vs returning (repeat) customers
--   7. Customer purchase frequency distribution
-- ============================================================================

USE ShopSphere_Ecommerce_DB;

-- 1. Top 10 customers by purchase value
SELECT *
FROM vw_top_10_customers;

-- 2. Total customers overview (includes duplicate profile awareness)
SELECT
    COUNT(*) AS total_customer_profiles,
    COUNT(DISTINCT NULLIF(LOWER(TRIM(email)), '')) AS distinct_non_null_emails,
    SUM(CASE WHEN email IS NULL THEN 1 ELSE 0 END) AS missing_email_count,
    SUM(CASE WHEN mobile_number IS NULL THEN 1 ELSE 0 END) AS missing_mobile_count,
    SUM(CASE WHEN city IS NULL THEN 1 ELSE 0 END) AS missing_city_count,
    (SELECT COUNT(DISTINCT customer_id) FROM Orders WHERE customer_id IS NOT NULL) AS customers_with_orders,
    COUNT(*) - (SELECT COUNT(DISTINCT customer_id) FROM Orders WHERE customer_id IS NOT NULL) AS customers_without_orders
FROM Customers;

-- 3. City-wise customers
SELECT
    COALESCE(city, 'Unknown / Missing City') AS city,
    COUNT(*) AS total_customer_profiles,
    ROUND(100.0 * COUNT(*) / NULLIF(SUM(COUNT(*)) OVER (), 0), 2) AS customer_share_pct
FROM Customers
GROUP BY COALESCE(city, 'Unknown / Missing City')
ORDER BY total_customer_profiles DESC;

-- 4. City-wise sales
SELECT *
FROM vw_city_wise_sales;

-- 5. Repeat customers (> 1 order)
SELECT *
FROM vw_repeat_customers;

-- 6. New (One-Time = 1 order) vs Returning (Repeat > 1 order) vs Inactive (0 orders) customers
WITH cust_orders AS (
    SELECT
        o.customer_id,
        COUNT(DISTINCT o.order_id) AS order_count,
        SUM(CASE WHEN oi.quantity > 0 THEN oi.line_amount ELSE 0 END) AS purchase_value
    FROM Orders o
    LEFT JOIN Order_Items oi ON o.order_id = oi.order_id
    WHERE o.customer_id IS NOT NULL
    GROUP BY o.customer_id
),
segmented AS (
    SELECT
        c.customer_id,
        COALESCE(co.order_count, 0) AS order_count,
        COALESCE(co.purchase_value, 0.00) AS purchase_value,
        CASE
            WHEN COALESCE(co.order_count, 0) = 0 THEN 'No Orders (Inactive)'
            WHEN co.order_count = 1 THEN 'One-Time (Single Order)'
            ELSE 'Returning (Repeat > 1 Order)'
        END AS customer_segment
    FROM Customers c
    LEFT JOIN cust_orders co ON c.customer_id = co.customer_id
)
SELECT
    customer_segment,
    COUNT(*) AS customer_count,
    ROUND(100.0 * COUNT(*) / NULLIF(SUM(COUNT(*)) OVER (), 0), 2) AS customer_share_pct,
    SUM(order_count) AS total_orders,
    ROUND(SUM(purchase_value), 2) AS total_purchase_value,
    ROUND(AVG(CASE WHEN order_count > 0 THEN purchase_value END), 2) AS avg_value_per_active_customer
FROM segmented
GROUP BY customer_segment
ORDER BY total_orders DESC;

-- 7. Customer purchase frequency distribution
WITH cust_freq AS (
    SELECT
        c.customer_id,
        COUNT(DISTINCT o.order_id) AS order_frequency
    FROM Customers c
    LEFT JOIN Orders o ON c.customer_id = o.customer_id
    GROUP BY c.customer_id
)
SELECT
    order_frequency AS orders_placed,
    COUNT(*) AS customer_count,
    ROUND(100.0 * COUNT(*) / NULLIF(SUM(COUNT(*)) OVER (), 0), 2) AS customer_share_pct
FROM cust_freq
GROUP BY order_frequency
ORDER BY order_frequency;
