-- ============================================================================
-- ShopSphere E-Commerce Data Integration Platform
-- Member 4 – Product & Inventory Analysis Queries
-- Database: ShopSphere_Ecommerce_DB (MySQL 8.0+)
--
-- Covers Section 4.C (Product Analysis):
--   1. Top 10 selling products (by units sold)
--   2. Products with highest revenue
--   3. Category-wise sales
--   4. Brand-wise sales
--   5. Full product quantity sold catalog
--   6. Products with low stock (stock_quantity <= 20)
--   7. Low-stock products with high sales
-- ============================================================================

USE ShopSphere_Ecommerce_DB;

-- 1. Top 10 selling products by quantity sold (valid positive quantities)
SELECT
    p.product_id,
    p.product_name,
    p.category,
    p.brand,
    p.stock_quantity,
    COUNT(DISTINCT oi.order_id) AS order_count,
    SUM(oi.quantity) AS units_sold,
    ROUND(SUM(oi.line_amount), 2) AS gross_revenue,
    ROUND(SUM(CASE WHEN o.order_status NOT IN ('Cancelled', 'Returned') THEN oi.line_amount ELSE 0 END), 2) AS net_active_revenue
FROM Order_Items oi
INNER JOIN Orders o ON oi.order_id = o.order_id
INNER JOIN Products p ON oi.product_id = p.product_id
WHERE oi.quantity > 0
GROUP BY p.product_id, p.product_name, p.category, p.brand, p.stock_quantity
ORDER BY units_sold DESC, gross_revenue DESC
LIMIT 10;

-- 2. Top 10 products by highest gross revenue
SELECT *
FROM vw_top_10_selling_products;

-- 3. Category-wise sales
SELECT *
FROM vw_category_wise_sales;

-- 4. Brand-wise sales (valid positive quantities; includes unmapped bucket)
WITH brand_agg AS (
    SELECT
        COALESCE(p.brand, 'Unmapped / Invalid Product') AS brand,
        COUNT(DISTINCT oi.order_id) AS order_count,
        SUM(oi.quantity) AS units_sold,
        ROUND(SUM(oi.line_amount), 2) AS gross_revenue,
        ROUND(SUM(CASE WHEN o.order_status NOT IN ('Cancelled', 'Returned') THEN oi.line_amount ELSE 0 END), 2) AS net_active_revenue
    FROM Order_Items oi
    INNER JOIN Orders o ON oi.order_id = o.order_id
    LEFT JOIN Products p ON oi.product_id = p.product_id
    WHERE oi.quantity > 0
    GROUP BY COALESCE(p.brand, 'Unmapped / Invalid Product')
)
SELECT
    brand_agg.*,
    ROUND(100.0 * gross_revenue / NULLIF(SUM(gross_revenue) OVER (), 0), 2) AS revenue_share_pct
FROM brand_agg
ORDER BY gross_revenue DESC;

-- 5. Complete product quantity sold & revenue performance
SELECT
    p.product_id,
    p.product_name,
    p.category,
    p.brand,
    p.unit_price,
    p.stock_quantity,
    COUNT(DISTINCT CASE WHEN oi.quantity > 0 THEN oi.order_id END) AS valid_order_count,
    COALESCE(SUM(CASE WHEN oi.quantity > 0 THEN oi.quantity ELSE 0 END), 0) AS total_units_sold,
    ROUND(COALESCE(SUM(CASE WHEN oi.quantity > 0 THEN oi.line_amount ELSE 0 END), 0.00), 2) AS gross_revenue
FROM Products p
LEFT JOIN Order_Items oi ON p.product_id = oi.product_id
GROUP BY p.product_id, p.product_name, p.category, p.brand, p.unit_price, p.stock_quantity
ORDER BY total_units_sold DESC, gross_revenue DESC;

-- 6. Low-stock products (stock_quantity <= 20)
SELECT
    product_id,
    product_name,
    category,
    brand,
    unit_price,
    stock_quantity
FROM Products
WHERE stock_quantity <= 20
ORDER BY stock_quantity ASC, product_id;

-- 7. Low-stock products with high sales (velocity & restock priority)
SELECT *
FROM vw_low_stock_high_sales_products;
