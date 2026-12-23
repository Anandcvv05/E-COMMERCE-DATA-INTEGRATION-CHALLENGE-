-- ============================================================================
-- ShopSphere E-Commerce Data Integration Platform
-- Member 3 (Lokeshwar) – Table Creation DDL
-- Target Engine: MySQL 8.0+ (InnoDB, utf8mb4)
-- Database: ShopSphere_Ecommerce_DB
-- ============================================================================

CREATE DATABASE IF NOT EXISTS ShopSphere_Ecommerce_DB
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_0900_ai_ci;

USE ShopSphere_Ecommerce_DB;

-- ----------------------------------------------------------------------------
-- 1. Customers
-- Source: data/cleaned/customer_master.csv
-- Note: email and mobile_number are intentionally non-UNIQUE because source
--       data contains duplicate customer profiles (CUST056–CUST060) and
--       cleaned missing values; duplicates are preserved for auditing.
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS Customers (
    customer_id       VARCHAR(20)  NOT NULL,
    customer_name     VARCHAR(150) NOT NULL,
    email             VARCHAR(255) NULL,
    mobile_number     VARCHAR(20)  NULL,
    city              VARCHAR(100) NULL,
    registration_date DATE         NULL,
    created_at        TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at        TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT pk_customers PRIMARY KEY (customer_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- ----------------------------------------------------------------------------
-- 2. Products
-- Source: data/cleaned/product_master.csv
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS Products (
    product_id     VARCHAR(20)   NOT NULL,
    product_name   VARCHAR(200)  NOT NULL,
    category       VARCHAR(100)  NOT NULL,
    brand          VARCHAR(100)  NOT NULL,
    unit_price     DECIMAL(12,2) NOT NULL,
    stock_quantity INT           NOT NULL,
    created_at     TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at     TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT pk_products PRIMARY KEY (product_id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- ----------------------------------------------------------------------------
-- 3. Orders
-- Source: data/cleaned/unified_orders.csv (deduplicated on source_order_id)
-- Notes:
--   - source_order_id preserves original WEB*/MOB* identifier for payment and
--     delivery reconciliation and enforces UNIQUE order lineage.
--   - customer_id is nullable to preserve orders with missing/unmatched
--     customer references while enforcing FK validity for non-NULL values.
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS Orders (
    order_id            VARCHAR(20) NOT NULL,
    source_order_id     VARCHAR(30) NOT NULL,
    customer_id         VARCHAR(20) NULL,
    customer_mobile_raw VARCHAR(20) NULL,
    order_date          DATE        NULL,
    order_status        VARCHAR(30) NOT NULL,
    source_system       VARCHAR(20) NOT NULL,
    created_at          TIMESTAMP   NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at          TIMESTAMP   NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT pk_orders PRIMARY KEY (order_id),
    CONSTRAINT uq_orders_source_order_id UNIQUE (source_order_id),
    CONSTRAINT fk_orders_customer FOREIGN KEY (customer_id)
        REFERENCES Customers (customer_id)
        ON UPDATE CASCADE
        ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- ----------------------------------------------------------------------------
-- 4. Order_Items
-- Source: data/cleaned/unified_orders.csv (no separate order-items CSV exists)
-- Notes:
--   - Supports multiple line items per order (1:N from Orders).
--   - product_id is nullable so rows with invalid/unmapped source codes
--     (e.g., PROD999, ITEM999) are preserved with source_product_code intact
--     while enforcing FK validity for all non-NULL product_id values.
--   - quantity allows negative values solely so source anomalies (e.g., -1 on
--     ORD0088) are preserved and flagged during validation & reporting.
--   - line_amount is a STORED generated column (quantity * unit_price).
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS Order_Items (
    order_item_id       VARCHAR(30)   NOT NULL,
    order_id            VARCHAR(20)   NOT NULL,
    line_number         INT           NOT NULL DEFAULT 1,
    product_id          VARCHAR(20)   NULL,
    source_product_code VARCHAR(30)   NOT NULL,
    quantity            INT           NOT NULL,
    unit_price          DECIMAL(12,2) NOT NULL,
    line_amount         DECIMAL(14,2) GENERATED ALWAYS AS (quantity * unit_price) STORED,
    created_at          TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at          TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT pk_order_items PRIMARY KEY (order_item_id),
    CONSTRAINT uq_order_items_order_line UNIQUE (order_id, line_number),
    CONSTRAINT fk_order_items_order FOREIGN KEY (order_id)
        REFERENCES Orders (order_id)
        ON UPDATE CASCADE
        ON DELETE CASCADE,
    CONSTRAINT fk_order_items_product FOREIGN KEY (product_id)
        REFERENCES Products (product_id)
        ON UPDATE CASCADE
        ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- ----------------------------------------------------------------------------
-- 5. Payments
-- Source: data/cleaned/payment_transactions.csv
-- Notes:
--   - No UNIQUE constraint on order_id or order_reference: supports multiple
--     payment transactions (retries, splits, refunds) per order (1:N).
--   - order_id is nullable so orphan payments (e.g., WEB9991–WEB9994) are
--     preserved with original order_reference intact for reconciliation while
--     enforcing FK validity for all matched orders.
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS Payments (
    payment_id      VARCHAR(20)   NOT NULL,
    order_id        VARCHAR(20)   NULL,
    order_reference VARCHAR(30)   NOT NULL,
    payment_date    DATE          NULL,
    payment_method  VARCHAR(50)   NOT NULL,
    payment_amount  DECIMAL(12,2) NOT NULL,
    payment_status  VARCHAR(30)   NOT NULL,
    created_at      TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT pk_payments PRIMARY KEY (payment_id),
    CONSTRAINT fk_payments_order FOREIGN KEY (order_id)
        REFERENCES Orders (order_id)
        ON UPDATE CASCADE
        ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- ----------------------------------------------------------------------------
-- 6. Deliveries
-- Source: data/cleaned/delivery_information.csv
-- Notes:
--   - No UNIQUE constraint on order_id or order_reference: supports multiple
--     delivery records (attempts, re-shipments, returns) per order (1:N).
--   - order_id is nullable to support orphan delivery preservation if needed.
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS Deliveries (
    delivery_id     VARCHAR(20)  NOT NULL,
    order_id        VARCHAR(20)  NULL,
    order_reference VARCHAR(30)  NOT NULL,
    courier_partner VARCHAR(100) NOT NULL,
    dispatch_date   DATE         NULL,
    delivery_date   DATE         NULL,
    delivery_status VARCHAR(30)  NOT NULL,
    created_at      TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at      TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT pk_deliveries PRIMARY KEY (delivery_id),
    CONSTRAINT fk_deliveries_order FOREIGN KEY (order_id)
        REFERENCES Orders (order_id)
        ON UPDATE CASCADE
        ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;
