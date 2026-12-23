-- ============================================================================
-- ShopSphere E-Commerce Data Integration Platform
-- Member 4 – Payment Analysis Queries
-- Database: ShopSphere_Ecommerce_DB (MySQL 8.0+)
--
-- Covers Section 4.E (Payment Analysis):
--   1. Payment method summary
--   2. Successful payments
--   3. Failed payments
--   4. Pending payments
--   5. Total successful payment amount (matched vs orphan separated)
--   6. Payment status distribution
-- ============================================================================

USE ShopSphere_Ecommerce_DB;

-- 1. Payment method summary
SELECT *
FROM vw_payment_method_summary;

-- 2. Successful payments (detail + match indicator)
SELECT
    p.payment_id,
    p.order_id,
    p.order_reference,
    CASE WHEN p.order_id IS NULL THEN 'ORPHAN (NO ORDER)' ELSE 'MATCHED' END AS order_match_status,
    o.source_system,
    o.order_status,
    p.payment_date,
    p.payment_method,
    p.payment_amount,
    p.payment_status
FROM Payments p
LEFT JOIN Orders o ON p.order_id = o.order_id
WHERE p.payment_status = 'Success'
ORDER BY p.payment_amount DESC, p.payment_id;

-- 3. Failed payments report
SELECT *
FROM vw_failed_payment_report;

-- 4. Pending payments report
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
WHERE p.payment_status = 'Pending'
ORDER BY p.payment_amount DESC, p.payment_id;

-- 5. Total successful payment amount (matched vs orphan breakdown)
SELECT
    CASE WHEN order_id IS NULL THEN 'Orphan Payments (No Matching Order)' ELSE 'Matched to Orders' END AS payment_bucket,
    COUNT(*) AS transaction_count,
    ROUND(SUM(payment_amount), 2) AS total_success_amount
FROM Payments
WHERE payment_status = 'Success'
GROUP BY CASE WHEN order_id IS NULL THEN 'Orphan Payments (No Matching Order)' ELSE 'Matched to Orders' END
UNION ALL
SELECT
    'TOTAL SUCCESS PAYMENTS (ALL)' AS payment_bucket,
    COUNT(*) AS transaction_count,
    ROUND(SUM(payment_amount), 2) AS total_success_amount
FROM Payments
WHERE payment_status = 'Success';

-- 6. Payment status distribution
SELECT
    payment_status,
    COUNT(*) AS transaction_count,
    ROUND(100.0 * COUNT(*) / NULLIF(SUM(COUNT(*)) OVER (), 0), 2) AS tx_share_pct,
    ROUND(SUM(payment_amount), 2) AS total_amount,
    ROUND(100.0 * SUM(payment_amount) / NULLIF(SUM(SUM(payment_amount)) OVER (), 0), 2) AS amount_share_pct
FROM Payments
GROUP BY payment_status
ORDER BY transaction_count DESC;
