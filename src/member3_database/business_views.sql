-- ============================================================================
-- ShopSphere E-Commerce Data Integration Platform
-- Member 3 (Lokeshwar) – Business Analysis & Reconciliation Views for Member 4
-- Target Engine: MySQL 8.0+
-- Database: ShopSphere_Ecommerce_DB
--
-- Design Principle:
--   Every order-level revenue view pre-aggregates Order_Items and Payments in
--   separate CTEs keyed by order_id BEFORE joining. This guarantees ZERO
--   double-counting even when an order contains multiple line items or
--   multiple payment transactions.
-- ============================================================================

USE ShopSphere_Ecommerce_DB;

-- ============================================================================
-- PART A: 17 REQUIRED BUSINESS ANALYSIS VIEWS
-- ============================================================================

-- 1. Total orders summary
CREATE OR REPLACE VIEW vw_kpi_total_orders AS
SELECT
    COUNT(*) AS total_orders,
    COUNT(DISTINCT customer_id) AS distinct_known_customers,
    SUM(CASE WHEN customer_id IS NULL THEN 1 ELSE 0 END) AS orders_missing_customer,
    SUM(CASE WHEN source_system = 'Website' THEN 1 ELSE 0 END) AS website_orders,
    SUM(CASE WHEN source_system = 'Mobile' THEN 1 ELSE 0 END) AS mobile_orders,
    SUM(CASE WHEN order_status = 'Confirmed' THEN 1 ELSE 0 END) AS confirmed_orders,
    SUM(CASE WHEN order_status = 'Shipped' THEN 1 ELSE 0 END) AS shipped_orders,
    SUM(CASE WHEN order_status = 'Delivered' THEN 1 ELSE 0 END) AS delivered_orders,
    SUM(CASE WHEN order_status = 'Cancelled' THEN 1 ELSE 0 END) AS cancelled_orders,
    SUM(CASE WHEN order_status = 'Returned' THEN 1 ELSE 0 END) AS returned_orders
FROM Orders;

-- 2. Total revenue KPI summary (no double-counting)
CREATE OR REPLACE VIEW vw_kpi_total_revenue AS
WITH order_totals AS (
    SELECT
        order_id,
        SUM(CASE WHEN quantity > 0 THEN line_amount ELSE 0 END) AS valid_order_amount,
        SUM(CASE WHEN quantity <= 0 THEN line_amount ELSE 0 END) AS negative_line_amount
    FROM Order_Items
    GROUP BY order_id
),
payment_totals AS (
    SELECT
        order_id,
        SUM(CASE WHEN payment_status = 'Success' THEN payment_amount ELSE 0 END) AS matched_success_payments,
        SUM(CASE WHEN payment_status = 'Refunded' THEN payment_amount ELSE 0 END) AS matched_refunded_payments
    FROM Payments
    WHERE order_id IS NOT NULL
    GROUP BY order_id
),
orphan_payments AS (
    SELECT
        COALESCE(SUM(CASE WHEN payment_status = 'Success' THEN payment_amount ELSE 0 END), 0.00) AS orphan_success_payments
    FROM Payments
    WHERE order_id IS NULL
)
SELECT
    ROUND(COALESCE(SUM(ot.valid_order_amount), 0.00), 2) AS gross_valid_order_value,
    ROUND(COALESCE(SUM(CASE WHEN o.order_status NOT IN ('Cancelled', 'Returned') THEN ot.valid_order_amount ELSE 0 END), 0.00), 2) AS net_active_order_value,
    ROUND(COALESCE(SUM(pt.matched_success_payments), 0.00), 2) AS collected_matched_revenue,
    ROUND(MAX(op.orphan_success_payments), 2) AS orphan_unmatched_success_payments,
    ROUND(COALESCE(SUM(pt.matched_success_payments), 0.00) + MAX(op.orphan_success_payments), 2) AS total_success_payments_all,
    ROUND(COALESCE(SUM(pt.matched_refunded_payments), 0.00), 2) AS refunded_amount,
    ROUND(COALESCE(SUM(ot.negative_line_amount), 0.00), 2) AS flagged_negative_item_amount
FROM Orders o
LEFT JOIN order_totals ot ON o.order_id = ot.order_id
LEFT JOIN payment_totals pt ON o.order_id = pt.order_id
CROSS JOIN orphan_payments op;

-- 3. Website vs Mobile application sales
CREATE OR REPLACE VIEW vw_sales_website_vs_mobile AS
WITH order_totals AS (
    SELECT
        order_id,
        SUM(CASE WHEN quantity > 0 THEN quantity ELSE 0 END) AS total_units,
        SUM(CASE WHEN quantity > 0 THEN line_amount ELSE 0 END) AS order_amount
    FROM Order_Items
    GROUP BY order_id
),
payment_totals AS (
    SELECT
        order_id,
        SUM(CASE WHEN payment_status = 'Success' THEN payment_amount ELSE 0 END) AS collected_amount
    FROM Payments
    WHERE order_id IS NOT NULL
    GROUP BY order_id
),
channel_agg AS (
    SELECT
        o.source_system,
        COUNT(*) AS total_orders,
        SUM(CASE WHEN o.order_status NOT IN ('Cancelled', 'Returned') THEN 1 ELSE 0 END) AS active_orders,
        COALESCE(SUM(ot.total_units), 0) AS total_units_sold,
        ROUND(COALESCE(SUM(ot.order_amount), 0.00), 2) AS gross_order_value,
        ROUND(COALESCE(SUM(CASE WHEN o.order_status NOT IN ('Cancelled', 'Returned') THEN ot.order_amount ELSE 0 END), 0.00), 2) AS net_active_order_value,
        ROUND(COALESCE(SUM(pt.collected_amount), 0.00), 2) AS collected_revenue,
        ROUND(AVG(ot.order_amount), 2) AS avg_order_value
    FROM Orders o
    LEFT JOIN order_totals ot ON o.order_id = ot.order_id
    LEFT JOIN payment_totals pt ON o.order_id = pt.order_id
    GROUP BY o.source_system
)
SELECT
    c.*,
    ROUND(100.0 * c.gross_order_value / NULLIF(SUM(c.gross_order_value) OVER (), 0), 2) AS gross_value_share_pct
FROM channel_agg c
ORDER BY c.gross_order_value DESC;

-- 4. Monthly revenue (preserves NULL order_date explicitly for transparency)
CREATE OR REPLACE VIEW vw_monthly_revenue AS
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
        SUM(CASE WHEN payment_status = 'Success' THEN payment_amount ELSE 0 END) AS collected_amount
    FROM Payments
    WHERE order_id IS NOT NULL
    GROUP BY order_id
)
SELECT
    COALESCE(DATE_FORMAT(o.order_date, '%Y-%m'), 'Unknown (Missing Date)') AS order_month,
    COUNT(*) AS total_orders,
    ROUND(COALESCE(SUM(ot.order_amount), 0.00), 2) AS gross_order_value,
    ROUND(COALESCE(SUM(CASE WHEN o.order_status NOT IN ('Cancelled', 'Returned') THEN ot.order_amount ELSE 0 END), 0.00), 2) AS net_active_order_value,
    ROUND(COALESCE(SUM(pt.collected_amount), 0.00), 2) AS collected_revenue
FROM Orders o
LEFT JOIN order_totals ot ON o.order_id = ot.order_id
LEFT JOIN payment_totals pt ON o.order_id = pt.order_id
GROUP BY COALESCE(DATE_FORMAT(o.order_date, '%Y-%m'), 'Unknown (Missing Date)')
ORDER BY order_month;

-- 5. Daily revenue (preserves NULL order_date explicitly)
CREATE OR REPLACE VIEW vw_daily_revenue AS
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
        SUM(CASE WHEN payment_status = 'Success' THEN payment_amount ELSE 0 END) AS collected_amount
    FROM Payments
    WHERE order_id IS NOT NULL
    GROUP BY order_id
)
SELECT
    o.order_date,
    COALESCE(DATE_FORMAT(o.order_date, '%Y-%m-%d'), 'Unknown (Missing Date)') AS order_date_label,
    COUNT(*) AS total_orders,
    ROUND(COALESCE(SUM(ot.order_amount), 0.00), 2) AS gross_order_value,
    ROUND(COALESCE(SUM(pt.collected_amount), 0.00), 2) AS collected_revenue
FROM Orders o
LEFT JOIN order_totals ot ON o.order_id = ot.order_id
LEFT JOIN payment_totals pt ON o.order_id = pt.order_id
GROUP BY o.order_date, COALESCE(DATE_FORMAT(o.order_date, '%Y-%m-%d'), 'Unknown (Missing Date)')
ORDER BY (o.order_date IS NULL), o.order_date;

-- 6. Top 10 selling products (by gross valid order value & units)
CREATE OR REPLACE VIEW vw_top_10_selling_products AS
SELECT
    p.product_id,
    p.product_name,
    p.category,
    p.brand,
    COUNT(DISTINCT oi.order_id) AS order_count,
    SUM(CASE WHEN oi.quantity > 0 THEN oi.quantity ELSE 0 END) AS units_sold,
    ROUND(SUM(CASE WHEN oi.quantity > 0 THEN oi.line_amount ELSE 0 END), 2) AS total_sales_value,
    ROUND(SUM(CASE WHEN oi.quantity > 0 AND o.order_status NOT IN ('Cancelled', 'Returned') THEN oi.line_amount ELSE 0 END), 2) AS net_active_sales_value
FROM Order_Items oi
INNER JOIN Orders o ON oi.order_id = o.order_id
INNER JOIN Products p ON oi.product_id = p.product_id
WHERE oi.quantity > 0
GROUP BY p.product_id, p.product_name, p.category, p.brand
ORDER BY total_sales_value DESC, units_sold DESC
LIMIT 10;

-- 7. Top 10 customers by purchase value (no double-counting)
CREATE OR REPLACE VIEW vw_top_10_customers AS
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
        SUM(CASE WHEN payment_status = 'Success' THEN payment_amount ELSE 0 END) AS collected_amount
    FROM Payments
    WHERE order_id IS NOT NULL
    GROUP BY order_id
)
SELECT
    c.customer_id,
    c.customer_name,
    COALESCE(c.city, 'Unknown') AS city,
    COUNT(DISTINCT o.order_id) AS total_orders,
    ROUND(COALESCE(SUM(ot.order_amount), 0.00), 2) AS total_purchase_value,
    ROUND(COALESCE(SUM(pt.collected_amount), 0.00), 2) AS total_paid_amount
FROM Customers c
INNER JOIN Orders o ON c.customer_id = o.customer_id
LEFT JOIN order_totals ot ON o.order_id = ot.order_id
LEFT JOIN payment_totals pt ON o.order_id = pt.order_id
GROUP BY c.customer_id, c.customer_name, COALESCE(c.city, 'Unknown')
ORDER BY total_purchase_value DESC, total_orders DESC
LIMIT 10;

-- 8. Category-wise sales
CREATE OR REPLACE VIEW vw_category_wise_sales AS
WITH category_agg AS (
    SELECT
        COALESCE(p.category, 'Unmapped / Invalid Product') AS category,
        COUNT(DISTINCT oi.order_id) AS total_orders,
        SUM(CASE WHEN oi.quantity > 0 THEN oi.quantity ELSE 0 END) AS total_units_sold,
        ROUND(SUM(CASE WHEN oi.quantity > 0 THEN oi.line_amount ELSE 0 END), 2) AS gross_sales_value,
        ROUND(SUM(CASE WHEN oi.quantity > 0 AND o.order_status NOT IN ('Cancelled', 'Returned') THEN oi.line_amount ELSE 0 END), 2) AS net_active_sales_value
    FROM Order_Items oi
    INNER JOIN Orders o ON oi.order_id = o.order_id
    LEFT JOIN Products p ON oi.product_id = p.product_id
    WHERE oi.quantity > 0
    GROUP BY COALESCE(p.category, 'Unmapped / Invalid Product')
)
SELECT
    ca.*,
    ROUND(100.0 * ca.gross_sales_value / NULLIF(SUM(ca.gross_sales_value) OVER (), 0), 2) AS sales_share_pct
FROM category_agg ca
ORDER BY ca.gross_sales_value DESC;

-- 9. Payment method summary
CREATE OR REPLACE VIEW vw_payment_method_summary AS
SELECT
    payment_method,
    COUNT(*) AS total_transactions,
    ROUND(SUM(payment_amount), 2) AS total_attempted_amount,
    SUM(CASE WHEN payment_status = 'Success' THEN 1 ELSE 0 END) AS success_count,
    ROUND(SUM(CASE WHEN payment_status = 'Success' THEN payment_amount ELSE 0 END), 2) AS success_amount,
    SUM(CASE WHEN payment_status = 'Failed' THEN 1 ELSE 0 END) AS failed_count,
    ROUND(SUM(CASE WHEN payment_status = 'Failed' THEN payment_amount ELSE 0 END), 2) AS failed_amount,
    SUM(CASE WHEN payment_status = 'Refunded' THEN 1 ELSE 0 END) AS refunded_count,
    ROUND(SUM(CASE WHEN payment_status = 'Refunded' THEN payment_amount ELSE 0 END), 2) AS refunded_amount,
    SUM(CASE WHEN payment_status = 'Pending' THEN 1 ELSE 0 END) AS pending_count,
    ROUND(SUM(CASE WHEN payment_status = 'Pending' THEN payment_amount ELSE 0 END), 2) AS pending_amount,
    ROUND(100.0 * SUM(CASE WHEN payment_status = 'Success' THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0), 2) AS success_rate_pct
FROM Payments
GROUP BY payment_method
ORDER BY success_amount DESC;

-- 10. Failed payment report
CREATE OR REPLACE VIEW vw_failed_payment_report AS
SELECT
    p.payment_id,
    p.order_id,
    p.order_reference,
    o.source_system,
    o.customer_id,
    COALESCE(c.customer_name, 'Unknown / Missing') AS customer_name,
    p.payment_date,
    p.payment_method,
    p.payment_amount,
    p.payment_status,
    o.order_status
FROM Payments p
LEFT JOIN Orders o ON p.order_id = o.order_id
LEFT JOIN Customers c ON o.customer_id = c.customer_id
WHERE p.payment_status = 'Failed'
ORDER BY p.payment_amount DESC, p.payment_id;

-- 11. Cancelled orders report
CREATE OR REPLACE VIEW vw_cancelled_orders AS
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
        SUM(CASE WHEN payment_status = 'Success' THEN payment_amount ELSE 0 END) AS success_paid_amount,
        GROUP_CONCAT(DISTINCT payment_status ORDER BY payment_status SEPARATOR ', ') AS payment_statuses
    FROM Payments
    WHERE order_id IS NOT NULL
    GROUP BY order_id
),
delivery_latest AS (
    SELECT
        order_id,
        GROUP_CONCAT(DISTINCT delivery_status ORDER BY delivery_status SEPARATOR ', ') AS delivery_statuses
    FROM Deliveries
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
    ROUND(COALESCE(pt.success_paid_amount, 0.00), 2) AS success_paid_amount,
    COALESCE(pt.payment_statuses, 'No Payment Record') AS payment_statuses,
    COALESCE(dl.delivery_statuses, 'No Delivery Record') AS delivery_statuses
FROM Orders o
LEFT JOIN Customers c ON o.customer_id = c.customer_id
LEFT JOIN order_totals ot ON o.order_id = ot.order_id
LEFT JOIN payment_totals pt ON o.order_id = pt.order_id
LEFT JOIN delivery_latest dl ON o.order_id = dl.order_id
WHERE o.order_status = 'Cancelled'
ORDER BY o.order_id;

-- 12. Pending & in-transit deliveries
CREATE OR REPLACE VIEW vw_pending_deliveries AS
SELECT
    d.delivery_id,
    d.order_id,
    d.order_reference,
    o.source_system,
    o.order_status,
    o.customer_id,
    COALESCE(c.customer_name, 'Unknown / Missing') AS customer_name,
    COALESCE(c.city, 'Unknown') AS city,
    d.courier_partner,
    d.dispatch_date,
    d.delivery_date,
    d.delivery_status
FROM Deliveries d
LEFT JOIN Orders o ON d.order_id = o.order_id
LEFT JOIN Customers c ON o.customer_id = c.customer_id
WHERE d.delivery_status IN ('Pending', 'In Transit')
ORDER BY d.delivery_status, d.courier_partner, d.delivery_id;

-- 13. Delivered vs returned orders
CREATE OR REPLACE VIEW vw_delivered_vs_returned_orders AS
SELECT
    'Orders Table (order_status)' AS metric_source,
    order_status AS status_label,
    COUNT(*) AS record_count,
    ROUND(100.0 * COUNT(*) / NULLIF(SUM(COUNT(*)) OVER (), 0), 2) AS pct_of_compared
FROM Orders
WHERE order_status IN ('Delivered', 'Returned')
GROUP BY order_status
UNION ALL
SELECT
    'Deliveries Table (delivery_status)' AS metric_source,
    delivery_status AS status_label,
    COUNT(*) AS record_count,
    ROUND(100.0 * COUNT(*) / NULLIF(
        (SELECT COUNT(*) FROM Deliveries WHERE delivery_status IN ('Delivered', 'Returned')), 0
    ), 2) AS pct_of_compared
FROM Deliveries
WHERE delivery_status IN ('Delivered', 'Returned')
GROUP BY delivery_status;

-- 14. City-wise sales (no double-counting)
CREATE OR REPLACE VIEW vw_city_wise_sales AS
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
        SUM(CASE WHEN payment_status = 'Success' THEN payment_amount ELSE 0 END) AS collected_amount
    FROM Payments
    WHERE order_id IS NOT NULL
    GROUP BY order_id
)
SELECT
    COALESCE(c.city, 'Unknown / Missing City') AS city,
    COUNT(DISTINCT o.customer_id) AS unique_customers,
    COUNT(DISTINCT o.order_id) AS total_orders,
    ROUND(COALESCE(SUM(ot.order_amount), 0.00), 2) AS gross_order_value,
    ROUND(COALESCE(SUM(CASE WHEN o.order_status NOT IN ('Cancelled', 'Returned') THEN ot.order_amount ELSE 0 END), 0.00), 2) AS net_active_order_value,
    ROUND(COALESCE(SUM(pt.collected_amount), 0.00), 2) AS collected_revenue
FROM Orders o
LEFT JOIN Customers c ON o.customer_id = c.customer_id
LEFT JOIN order_totals ot ON o.order_id = ot.order_id
LEFT JOIN payment_totals pt ON o.order_id = pt.order_id
GROUP BY COALESCE(c.city, 'Unknown / Missing City')
ORDER BY gross_order_value DESC;

-- 15. Repeat customers (customers with > 1 order)
CREATE OR REPLACE VIEW vw_repeat_customers AS
WITH order_totals AS (
    SELECT
        order_id,
        SUM(CASE WHEN quantity > 0 THEN line_amount ELSE 0 END) AS order_amount
    FROM Order_Items
    GROUP BY order_id
)
SELECT
    c.customer_id,
    c.customer_name,
    COALESCE(c.city, 'Unknown') AS city,
    COUNT(DISTINCT o.order_id) AS order_count,
    ROUND(COALESCE(SUM(ot.order_amount), 0.00), 2) AS total_purchase_value,
    MIN(o.order_date) AS first_known_order_date,
    MAX(o.order_date) AS last_known_order_date
FROM Customers c
INNER JOIN Orders o ON c.customer_id = o.customer_id
LEFT JOIN order_totals ot ON o.order_id = ot.order_id
GROUP BY c.customer_id, c.customer_name, COALESCE(c.city, 'Unknown')
HAVING COUNT(DISTINCT o.order_id) > 1
ORDER BY order_count DESC, total_purchase_value DESC;

-- 16. Low-stock products with high sales
CREATE OR REPLACE VIEW vw_low_stock_high_sales_products AS
SELECT
    p.product_id,
    p.product_name,
    p.category,
    p.brand,
    p.stock_quantity,
    COALESCE(SUM(CASE WHEN oi.quantity > 0 THEN oi.quantity ELSE 0 END), 0) AS total_units_sold,
    ROUND(COALESCE(SUM(CASE WHEN oi.quantity > 0 THEN oi.line_amount ELSE 0 END), 0.00), 2) AS total_sales_value,
    CASE
        WHEN p.stock_quantity <= 10 AND COALESCE(SUM(CASE WHEN oi.quantity > 0 THEN oi.quantity ELSE 0 END), 0) >= 10 THEN 'CRITICAL RESTOCK'
        WHEN p.stock_quantity <= 20 AND COALESCE(SUM(CASE WHEN oi.quantity > 0 THEN oi.quantity ELSE 0 END), 0) >= 10 THEN 'HIGH DEMAND - LOW STOCK'
        WHEN p.stock_quantity <= 15 THEN 'LOW STOCK - WATCH'
        ELSE 'HEALTHY'
    END AS stock_alert_status
FROM Products p
LEFT JOIN Order_Items oi ON p.product_id = oi.product_id
GROUP BY p.product_id, p.product_name, p.category, p.brand, p.stock_quantity
ORDER BY p.stock_quantity ASC, total_units_sold DESC;

-- 17. Order vs payment amount mismatches (full comparison view)
CREATE OR REPLACE VIEW vw_order_payment_mismatches AS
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
        COUNT(*) AS payment_tx_count,
        SUM(CASE WHEN payment_status = 'Success' THEN payment_amount ELSE 0 END) AS successful_paid_amount,
        GROUP_CONCAT(DISTINCT payment_status ORDER BY payment_status SEPARATOR ', ') AS payment_statuses
    FROM Payments
    WHERE order_id IS NOT NULL
    GROUP BY order_id
)
SELECT
    o.order_id,
    o.source_order_id,
    o.source_system,
    o.order_status,
    ROUND(COALESCE(ot.order_amount, 0.00), 2) AS order_amount,
    COALESCE(pt.payment_tx_count, 0) AS payment_tx_count,
    ROUND(COALESCE(pt.successful_paid_amount, 0.00), 2) AS successful_paid_amount,
    ROUND(COALESCE(ot.order_amount, 0.00) - COALESCE(pt.successful_paid_amount, 0.00), 2) AS payment_difference,
    COALESCE(pt.payment_statuses, 'NONE') AS payment_statuses,
    CASE
        WHEN pt.order_id IS NULL THEN 'MISSING PAYMENT'
        WHEN COALESCE(pt.successful_paid_amount, 0.00) = 0 THEN 'NO SUCCESSFUL PAYMENT'
        WHEN ABS(COALESCE(ot.order_amount, 0.00) - pt.successful_paid_amount) <= 0.01 THEN 'MATCH'
        ELSE 'MISMATCH'
    END AS reconciliation_status
FROM Orders o
LEFT JOIN order_totals ot ON o.order_id = ot.order_id
LEFT JOIN payment_totals pt ON o.order_id = pt.order_id;


-- ============================================================================
-- PART B: 6 RECONCILIATION VIEWS + EXECUTIVE SUMMARY (STEP 9)
-- ============================================================================

-- R1. Orders without payment records
CREATE OR REPLACE VIEW vw_recon_orders_without_payments AS
WITH order_totals AS (
    SELECT order_id, SUM(CASE WHEN quantity > 0 THEN line_amount ELSE 0 END) AS order_amount
    FROM Order_Items
    GROUP BY order_id
)
SELECT
    o.order_id,
    o.source_order_id,
    o.source_system,
    o.customer_id,
    o.order_date,
    o.order_status,
    ROUND(COALESCE(ot.order_amount, 0.00), 2) AS order_amount
FROM Orders o
LEFT JOIN order_totals ot ON o.order_id = ot.order_id
LEFT JOIN Payments p ON o.order_id = p.order_id
WHERE p.payment_id IS NULL
ORDER BY o.order_id;

-- R2. Payments without matching orders (orphan payments)
CREATE OR REPLACE VIEW vw_recon_orphan_payments AS
SELECT
    payment_id,
    order_reference,
    payment_date,
    payment_method,
    payment_amount,
    payment_status
FROM Payments
WHERE order_id IS NULL
ORDER BY payment_id;

-- R3. Order / payment amount mismatches (only orders with successful payment != order_amount)
CREATE OR REPLACE VIEW vw_recon_amount_mismatches AS
SELECT *
FROM vw_order_payment_mismatches
WHERE reconciliation_status = 'MISMATCH'
ORDER BY ABS(payment_difference) DESC;

-- R4. Cancelled orders with successful payments
CREATE OR REPLACE VIEW vw_recon_cancelled_with_success_payment AS
SELECT
    o.order_id,
    o.source_order_id,
    o.source_system,
    o.customer_id,
    o.order_date,
    o.order_status,
    p.payment_id,
    p.payment_date,
    p.payment_method,
    p.payment_amount,
    p.payment_status
FROM Orders o
INNER JOIN Payments p ON o.order_id = p.order_id
WHERE o.order_status = 'Cancelled'
  AND p.payment_status = 'Success'
ORDER BY o.order_id, p.payment_id;

-- R5. Paid orders without delivery records
CREATE OR REPLACE VIEW vw_recon_paid_without_delivery AS
WITH paid_orders AS (
    SELECT
        order_id,
        SUM(CASE WHEN payment_status = 'Success' THEN payment_amount ELSE 0 END) AS successful_paid_amount
    FROM Payments
    WHERE order_id IS NOT NULL
    GROUP BY order_id
    HAVING SUM(CASE WHEN payment_status = 'Success' THEN payment_amount ELSE 0 END) > 0
)
SELECT
    o.order_id,
    o.source_order_id,
    o.source_system,
    o.customer_id,
    o.order_date,
    o.order_status,
    ROUND(po.successful_paid_amount, 2) AS successful_paid_amount
FROM paid_orders po
INNER JOIN Orders o ON po.order_id = o.order_id
LEFT JOIN Deliveries d ON o.order_id = d.order_id
WHERE d.delivery_id IS NULL
ORDER BY o.order_id;

-- R6. Cancelled orders marked as delivered
CREATE OR REPLACE VIEW vw_recon_cancelled_marked_delivered AS
SELECT
    o.order_id,
    o.source_order_id,
    o.source_system,
    o.customer_id,
    o.order_date,
    o.order_status,
    d.delivery_id,
    d.courier_partner,
    d.dispatch_date,
    d.delivery_date,
    d.delivery_status
FROM Orders o
INNER JOIN Deliveries d ON o.order_id = d.order_id
WHERE o.order_status = 'Cancelled'
  AND d.delivery_status = 'Delivered'
ORDER BY o.order_id, d.delivery_id;

-- R7. Executive reconciliation exception counts
CREATE OR REPLACE VIEW vw_recon_summary AS
SELECT 'Orders Without Payment Records'     AS exception_type, COUNT(*) AS exception_count FROM vw_recon_orders_without_payments
UNION ALL
SELECT 'Payments Without Matching Orders',                      COUNT(*) FROM vw_recon_orphan_payments
UNION ALL
SELECT 'Order / Payment Amount Mismatches',                     COUNT(*) FROM vw_recon_amount_mismatches
UNION ALL
SELECT 'Cancelled Orders With Success Payment',                 COUNT(*) FROM vw_recon_cancelled_with_success_payment
UNION ALL
SELECT 'Paid Orders Without Delivery Records',                  COUNT(*) FROM vw_recon_paid_without_delivery
UNION ALL
SELECT 'Cancelled Orders Marked As Delivered',                  COUNT(*) FROM vw_recon_cancelled_marked_delivered;
