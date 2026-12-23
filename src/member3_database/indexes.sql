-- ============================================================================
-- ShopSphere E-Commerce Data Integration Platform
-- Member 3 (Lokeshwar) – Idempotent Database Indexes
-- Target Engine: MySQL 8.0+
-- Database: ShopSphere_Ecommerce_DB
--
-- Checks information_schema.STATISTICS before creating each index so that:
--   1. Existing PRIMARY KEY / UNIQUE / FK-leading indexes are NOT duplicated.
--   2. This script can be executed repeatedly without errors.
-- ============================================================================

USE ShopSphere_Ecommerce_DB;

DROP PROCEDURE IF EXISTS sp_create_index_if_missing;

DELIMITER $$
CREATE PROCEDURE sp_create_index_if_missing(
    IN p_table_name VARCHAR(64),
    IN p_index_name VARCHAR(64),
    IN p_column_list VARCHAR(255)
)
BEGIN
    DECLARE v_index_exists INT DEFAULT 0;
    DECLARE v_leading_col  VARCHAR(64);
    DECLARE v_covered      INT DEFAULT 0;

    -- Extract first column name (handles single- and multi-column index lists)
    SET v_leading_col = TRIM(SUBSTRING_INDEX(p_column_list, ',', 1));

    SELECT COUNT(*)
      INTO v_index_exists
      FROM information_schema.STATISTICS
     WHERE TABLE_SCHEMA = DATABASE()
       AND TABLE_NAME = p_table_name
       AND INDEX_NAME = p_index_name;

    -- For single-column indexes, also skip if an existing PK/UNIQUE/index
    -- already starts with that exact column.
    IF LOCATE(',', p_column_list) = 0 THEN
        SELECT COUNT(*)
          INTO v_covered
          FROM information_schema.STATISTICS
         WHERE TABLE_SCHEMA = DATABASE()
           AND TABLE_NAME = p_table_name
           AND COLUMN_NAME = v_leading_col
           AND SEQ_IN_INDEX = 1;
    END IF;

    IF v_index_exists = 0 AND v_covered = 0 THEN
        SET @ddl = CONCAT(
            'CREATE INDEX `', p_index_name, '` ON `', p_table_name, '` (', p_column_list, ')'
        );
        PREPARE stmt FROM @ddl;
        EXECUTE stmt;
        DEALLOCATE PREPARE stmt;
    END IF;
END$$
DELIMITER ;

-- Customers indexes
CALL sp_create_index_if_missing('Customers', 'idx_customers_city', 'city');
CALL sp_create_index_if_missing('Customers', 'idx_customers_mobile_number', 'mobile_number');

-- Products indexes
CALL sp_create_index_if_missing('Products', 'idx_products_category', 'category');

-- Orders indexes (order_id is PRIMARY KEY; source_order_id is UNIQUE)
CALL sp_create_index_if_missing('Orders', 'idx_orders_customer_id', 'customer_id');
CALL sp_create_index_if_missing('Orders', 'idx_orders_order_date', 'order_date');
CALL sp_create_index_if_missing('Orders', 'idx_orders_source_system', 'source_system');
CALL sp_create_index_if_missing('Orders', 'idx_orders_order_status', 'order_status');
CALL sp_create_index_if_missing('Orders', 'idx_orders_source_date', 'source_system, order_date');

-- Order_Items indexes (order_id is already leading column of uq_order_items_order_line)
CALL sp_create_index_if_missing('Order_Items', 'idx_order_items_product_id', 'product_id');

-- Payments indexes
CALL sp_create_index_if_missing('Payments', 'idx_payments_order_id', 'order_id');
CALL sp_create_index_if_missing('Payments', 'idx_payments_order_reference', 'order_reference');
CALL sp_create_index_if_missing('Payments', 'idx_payments_payment_status', 'payment_status');
CALL sp_create_index_if_missing('Payments', 'idx_payments_payment_date', 'payment_date');
CALL sp_create_index_if_missing('Payments', 'idx_payments_payment_method', 'payment_method');

-- Deliveries indexes
CALL sp_create_index_if_missing('Deliveries', 'idx_deliveries_order_id', 'order_id');
CALL sp_create_index_if_missing('Deliveries', 'idx_deliveries_order_reference', 'order_reference');
CALL sp_create_index_if_missing('Deliveries', 'idx_deliveries_delivery_status', 'delivery_status');
CALL sp_create_index_if_missing('Deliveries', 'idx_deliveries_courier_partner', 'courier_partner');

DROP PROCEDURE IF EXISTS sp_create_index_if_missing;

-- Inspect resulting indexes across all 6 tables
SELECT
    TABLE_NAME,
    INDEX_NAME,
    NON_UNIQUE,
    SEQ_IN_INDEX,
    COLUMN_NAME,
    INDEX_TYPE
FROM information_schema.STATISTICS
WHERE TABLE_SCHEMA = DATABASE()
  AND TABLE_NAME IN ('Customers', 'Products', 'Orders', 'Order_Items', 'Payments', 'Deliveries')
ORDER BY TABLE_NAME, INDEX_NAME, SEQ_IN_INDEX;
