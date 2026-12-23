-- ============================================================================
-- ShopSphere E-Commerce Data Integration Platform
-- Member 4 – Revenue Analysis Queries (Zero Double-Counting)
-- Database: ShopSphere_Ecommerce_DB (MySQL 8.0+)
--
-- Covers Section 4.B (Revenue Analysis):
--   1. Total order value (gross valid qty > 0 & net active excl. Cancelled/Returned)
--   2. Total successful payment revenue (matched vs orphan clearly separated)
--   3. Daily revenue
--   4. Monthly revenue
--   5. Yearly revenue (with NULL-date coverage transparency)
--   6. Average order value (AOV)
--   7. Revenue by source system (Website vs Mobile)
--   8. Revenue by product category
-- ============================================================================

USE ShopSphere_Ecommerce_DB;

-- 1, 2 & 6. Headline Revenue & AOV Summary (Order Value vs Successful Payment Revenue)
WITH order_totals AS (
    SELECT
        order_id,
        SUM(CASE WHEN quantity > 0 THEN line_amount ELSE 0 END) AS valid_order_amount,
        SUM(CASE WHEN quantity <= 0 THEN line_amount ELSE 0 END) AS negative_item_amount
    FROM Order_Items
    GROUP BY order_id
),
payment_totals AS (
    SELECT
        order_id,
        SUM(CASE WHEN payment_status = 'Success' THEN payment_amount ELSE 0 END) AS matched_success_amount,
        SUM(CASE WHEN payment_status = 'Refunded' THEN payment_amount ELSE 0 END) AS refunded_amount
    FROM Payments
    WHERE order_id IS NOT NULL
    GROUP BY order_id
),
orphan_totals AS (
    SELECT
        COALESCE(SUM(CASE WHEN payment_status = 'Success' THEN payment_amount ELSE 0 END), 0.00) AS orphan_success_amount
    FROM Payments
    WHERE order_id IS NULL
)
SELECT
    COUNT(o.order_id) AS total_orders,
    ROUND(COALESCE(SUM(ot.valid_order_amount), 0.00), 2) AS total_gross_valid_order_value,
    ROUND(COALESCE(SUM(CASE WHEN o.order_status NOT IN ('Cancelled', 'Returned') THEN ot.valid_order_amount ELSE 0 END), 0.00), 2) AS net_active_order_value,
    ROUND(COALESCE(SUM(ot.valid_order_amount), 0.00) / NULLIF(COUNT(o.order_id), 0), 2) AS gross_avg_order_value,
    ROUND(COALESCE(SUM(CASE WHEN o.order_status NOT IN ('Cancelled', 'Returned') THEN ot.valid_order_amount ELSE 0 END), 0.00)
          / NULLIF(SUM(CASE WHEN o.order_status NOT IN ('Cancelled', 'Returned') THEN 1 ELSE 0 END), 0), 2) AS active_avg_order_value,
    ROUND(COALESCE(SUM(pt.matched_success_amount), 0.00), 2) AS matched_successful_payment_revenue,
    ROUND(MAX(op.orphan_success_amount), 2) AS orphan_unmatched_success_payments,
    ROUND(COALESCE(SUM(pt.matched_success_amount), 0.00) + MAX(op.orphan_success_amount), 2) AS total_successful_payment_revenue_all,
    ROUND(COALESCE(SUM(pt.refunded_amount), 0.00), 2) AS refunded_payment_amount,
    ROUND(COALESCE(SUM(ot.negative_item_amount), 0.00), 2) AS flagged_negative_line_item_amount
FROM Orders o
LEFT JOIN order_totals ot ON o.order_id = ot.order_id
LEFT JOIN payment_totals pt ON o.order_id = pt.order_id
CROSS JOIN orphan_totals op;

-- 3. Daily revenue (preserves NULL order_date bucket transparently)
SELECT *
FROM vw_daily_revenue;

-- 4. Monthly revenue (preserves NULL order_date bucket transparently)
SELECT *
FROM vw_monthly_revenue;

-- 5. Yearly revenue (explicitly flags missing dates so management sees data coverage)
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
    COALESCE(CAST(YEAR(o.order_date) AS CHAR), 'Unknown (Missing Date)') AS order_year,
    COUNT(*) AS total_orders,
    ROUND(100.0 * COUNT(*) / NULLIF(SUM(COUNT(*)) OVER (), 0), 2) AS order_share_pct,
    ROUND(COALESCE(SUM(ot.order_amount), 0.00), 2) AS gross_order_value,
    ROUND(COALESCE(SUM(CASE WHEN o.order_status NOT IN ('Cancelled', 'Returned') THEN ot.order_amount ELSE 0 END), 0.00), 2) AS net_active_order_value,
    ROUND(COALESCE(SUM(pt.collected_amount), 0.00), 2) AS collected_matched_revenue
FROM Orders o
LEFT JOIN order_totals ot ON o.order_id = ot.order_id
LEFT JOIN payment_totals pt ON o.order_id = pt.order_id
GROUP BY COALESCE(CAST(YEAR(o.order_date) AS CHAR), 'Unknown (Missing Date)')
ORDER BY order_year;

-- 7. Revenue by source system (Website vs Mobile)
SELECT *
FROM vw_sales_website_vs_mobile;

-- 8. Revenue by product category
SELECT *
FROM vw_category_wise_sales;
