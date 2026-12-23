-- ============================================================================
-- ShopSphere E-Commerce Data Integration Platform
-- Member 3 (Lokeshwar) – Complete Consolidated Database Schema
-- Target Engine: MySQL 8.0+ (InnoDB, utf8mb4)
-- Database: ShopSphere_Ecommerce_DB
--
-- Includes:
--   1. Database creation
--   2. All 6 relational tables with PKs, UNIQUE keys, FKs, generated columns
--   3. Non-duplicate performance indexes with clean explicit names
-- ============================================================================

CREATE DATABASE IF NOT EXISTS ShopSphere_Ecommerce_DB
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_0900_ai_ci;

USE ShopSphere_Ecommerce_DB;

-- ============================================================================
-- TABLE 1: Customers
-- ============================================================================
CREATE TABLE IF NOT EXISTS Customers (
    customer_id       VARCHAR(20)  NOT NULL,
    customer_name     VARCHAR(150) NOT NULL,
    email             VARCHAR(255) NULL,
    mobile_number     VARCHAR(20)  NULL,
    city              VARCHAR(100) NULL,
    registration_date DATE         NULL,
    created_at        TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at        TIMESTAMP    NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT pk_customers PRIMARY KEY (customer_id),
    INDEX idx_customers_city (city),
    INDEX idx_customers_mobile_number (mobile_number)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- ============================================================================
-- TABLE 2: Products
-- ============================================================================
CREATE TABLE IF NOT EXISTS Products (
    product_id     VARCHAR(20)   NOT NULL,
    product_name   VARCHAR(200)  NOT NULL,
    category       VARCHAR(100)  NOT NULL,
    brand          VARCHAR(100)  NOT NULL,
    unit_price     DECIMAL(12,2) NOT NULL,
    stock_quantity INT           NOT NULL,
    created_at     TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at     TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
    CONSTRAINT pk_products PRIMARY KEY (product_id),
    INDEX idx_products_category (category)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- ============================================================================
-- TABLE 3: Orders
-- ============================================================================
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
    INDEX idx_orders_customer_id (customer_id),
    INDEX idx_orders_order_date (order_date),
    INDEX idx_orders_source_system (source_system),
    INDEX idx_orders_order_status (order_status),
    INDEX idx_orders_source_date (source_system, order_date),
    CONSTRAINT fk_orders_customer FOREIGN KEY (customer_id)
        REFERENCES Customers (customer_id)
        ON UPDATE CASCADE
        ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- ============================================================================
-- TABLE 4: Order_Items
-- ============================================================================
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
    INDEX idx_order_items_product_id (product_id),
    CONSTRAINT fk_order_items_order FOREIGN KEY (order_id)
        REFERENCES Orders (order_id)
        ON UPDATE CASCADE
        ON DELETE CASCADE,
    CONSTRAINT fk_order_items_product FOREIGN KEY (product_id)
        REFERENCES Products (product_id)
        ON UPDATE CASCADE
        ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- ============================================================================
-- TABLE 5: Payments
-- ============================================================================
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
    INDEX idx_payments_order_id (order_id),
    INDEX idx_payments_order_reference (order_reference),
    INDEX idx_payments_payment_status (payment_status),
    INDEX idx_payments_payment_date (payment_date),
    INDEX idx_payments_payment_method (payment_method),
    CONSTRAINT fk_payments_order FOREIGN KEY (order_id)
        REFERENCES Orders (order_id)
        ON UPDATE CASCADE
        ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- ============================================================================
-- TABLE 6: Deliveries
-- ============================================================================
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
    INDEX idx_deliveries_order_id (order_id),
    INDEX idx_deliveries_order_reference (order_reference),
    INDEX idx_deliveries_delivery_status (delivery_status),
    INDEX idx_deliveries_courier_partner (courier_partner),
    CONSTRAINT fk_deliveries_order FOREIGN KEY (order_id)
        REFERENCES Orders (order_id)
        ON UPDATE CASCADE
        ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_0900_ai_ci;

-- ============================================================================
-- ENTITY RELATIONSHIP SUMMARY
--   Customers   1 ──< Orders       (Orders.customer_id -> Customers.customer_id, nullable)
--   Orders      1 ──< Order_Items  (Order_Items.order_id -> Orders.order_id, NOT NULL)
--   Products    1 ──< Order_Items  (Order_Items.product_id -> Products.product_id, nullable)
--   Orders      1 ──< Payments     (Payments.order_id -> Orders.order_id, nullable)
--   Orders      1 ──< Deliveries   (Deliveries.order_id -> Orders.order_id, nullable)
-- ============================================================================
