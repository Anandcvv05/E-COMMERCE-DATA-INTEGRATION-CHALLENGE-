-- ============================================================================
-- ShopSphere E-Commerce Data Integration Platform
-- Member 4 – Delivery & Logistics Analysis Queries
-- Database: ShopSphere_Ecommerce_DB (MySQL 8.0+)
--
-- Covers Section 4.F (Delivery Analysis):
--   1. Delivered orders
--   2. Pending deliveries (Pending + In Transit)
--   3. Returned deliveries
--   4. Cancelled orders (order & delivery view)
--   5. Orders awaiting dispatch (no delivery record or Pending status)
--   6. Delivery status distribution
--   7. Courier partner performance
-- ============================================================================

USE ShopSphere_Ecommerce_DB;

-- 1. Delivered orders summary (orders marked Delivered vs delivery records marked Delivered)
SELECT
    'Orders (order_status = Delivered)' AS source_metric,
    COUNT(*) AS record_count
FROM Orders
WHERE order_status = 'Delivered'
UNION ALL
SELECT
    'Deliveries (delivery_status = Delivered)',
    COUNT(*)
FROM Deliveries
WHERE delivery_status = 'Delivered';

-- 2. Pending & In-Transit deliveries
SELECT *
FROM vw_pending_deliveries;

-- 3. Returned deliveries
SELECT
    d.delivery_id,
    d.order_id,
    d.order_reference,
    o.source_system,
    o.order_status,
    COALESCE(c.customer_name, 'Unknown / Missing') AS customer_name,
    COALESCE(c.city, 'Unknown') AS city,
    d.courier_partner,
    d.dispatch_date,
    d.delivery_date,
    d.delivery_status
FROM Deliveries d
LEFT JOIN Orders o ON d.order_id = o.order_id
LEFT JOIN Customers c ON o.customer_id = c.customer_id
WHERE d.delivery_status = 'Returned'
ORDER BY d.delivery_id;

-- 4. Cancelled orders report
SELECT *
FROM vw_cancelled_orders;

-- 5. Orders awaiting dispatch (non-cancelled orders with NO delivery row OR delivery_status = 'Pending')
SELECT
    o.order_id,
    o.source_order_id,
    o.source_system,
    o.order_status,
    COALESCE(c.customer_name, 'Unknown / Missing') AS customer_name,
    COALESCE(c.city, 'Unknown') AS city,
    COALESCE(d.delivery_id, 'NO DELIVERY RECORD') AS delivery_id,
    COALESCE(d.courier_partner, 'Unassigned') AS courier_partner,
    COALESCE(d.delivery_status, 'Awaiting Dispatch (No Record)') AS dispatch_state
FROM Orders o
LEFT JOIN Customers c ON o.customer_id = c.customer_id
LEFT JOIN Deliveries d ON o.order_id = d.order_id
WHERE o.order_status <> 'Cancelled'
  AND (d.delivery_id IS NULL OR d.delivery_status = 'Pending')
ORDER BY (d.delivery_id IS NULL) DESC, o.order_id;

-- 6. Delivery status distribution
SELECT
    delivery_status,
    COUNT(*) AS delivery_count,
    ROUND(100.0 * COUNT(*) / NULLIF(SUM(COUNT(*)) OVER (), 0), 2) AS delivery_share_pct
FROM Deliveries
GROUP BY delivery_status
ORDER BY delivery_count DESC;

-- 7. Courier partner performance (safe against NULL dispatch/delivery dates)
SELECT
    courier_partner,
    COUNT(*) AS total_shipments,
    SUM(CASE WHEN delivery_status = 'Delivered' THEN 1 ELSE 0 END) AS delivered_count,
    SUM(CASE WHEN delivery_status = 'In Transit' THEN 1 ELSE 0 END) AS in_transit_count,
    SUM(CASE WHEN delivery_status = 'Pending' THEN 1 ELSE 0 END) AS pending_count,
    SUM(CASE WHEN delivery_status = 'Returned' THEN 1 ELSE 0 END) AS returned_count,
    SUM(CASE WHEN delivery_status = 'Cancelled' THEN 1 ELSE 0 END) AS cancelled_count,
    ROUND(100.0 * SUM(CASE WHEN delivery_status = 'Delivered' THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0), 2) AS delivery_success_rate_pct,
    ROUND(100.0 * SUM(CASE WHEN delivery_status = 'Returned' THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0), 2) AS return_rate_pct,
    SUM(CASE WHEN dispatch_date IS NOT NULL AND delivery_date IS NOT NULL AND delivery_date >= dispatch_date THEN 1 ELSE 0 END) AS shipments_with_valid_transit_days,
    ROUND(AVG(CASE WHEN dispatch_date IS NOT NULL AND delivery_date IS NOT NULL AND delivery_date >= dispatch_date
                   THEN DATEDIFF(delivery_date, dispatch_date) END), 2) AS avg_transit_days_known_dates
FROM Deliveries
GROUP BY courier_partner
ORDER BY delivery_success_rate_pct DESC, total_shipments DESC;
