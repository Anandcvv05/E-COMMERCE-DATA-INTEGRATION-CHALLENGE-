"""Load Member 2's cleaned CSV datasets into ShopSphere_Ecommerce_DB.

Uses ONLY Member 2's actual cleaned outputs in data/cleaned/:
  1. customer_master.csv      -> Customers
  2. product_master.csv       -> Products
  3. unified_orders.csv       -> Orders (deduplicated on source_order_id)
  4. unified_orders.csv       -> Order_Items (1 line item per order currently)
  5. payment_transactions.csv -> Payments (orphan order_reference preserved with order_id=NULL)
  6. delivery_information.csv -> Deliveries (orphan order_reference preserved with order_id=NULL)

Design guarantees:
  - Idempotent: INSERT ... ON DUPLICATE KEY UPDATE prevents duplicates on re-runs.
  - Transactional: each table load runs in a transaction with rollback on failure.
  - Transparent: rejected duplicates and flagged FK/value anomalies are saved to
    src/member3_database/reports/ and logged — never silently discarded.
"""

from __future__ import annotations

import json
import logging
import re
import sys
from datetime import datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

import pandas as pd

from database_connection import (
    CLEANED_DATA_DIR,
    REPORTS_DIR,
    get_connection,
    get_db_config,
)

REPORTS_DIR.mkdir(parents=True, exist_ok=True)
LOG_FILE = REPORTS_DIR / "data_load.log"

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-7s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler(LOG_FILE, mode="w", encoding="utf-8"),
    ],
)
logger = logging.getLogger(__name__)

EXPECTED_FILES = {
    "customers": CLEANED_DATA_DIR / "customer_master.csv",
    "products": CLEANED_DATA_DIR / "product_master.csv",
    "orders": CLEANED_DATA_DIR / "unified_orders.csv",
    "payments": CLEANED_DATA_DIR / "payment_transactions.csv",
    "deliveries": CLEANED_DATA_DIR / "delivery_information.csv",
}


# ---------------------------------------------------------------------------
# Value conversion helpers (strict, NULL-safe)
# ---------------------------------------------------------------------------

def to_clean_str(value: Any) -> Optional[str]:
    if value is None or pd.isna(value):
        return None
    text = str(value).strip()
    if text == "" or text.lower() in {"nan", "nat", "none", "null"}:
        return None
    return text


def to_mobile_str(value: Any) -> Optional[str]:
    """Preserve cleaned mobile string while stripping float '.0' added by Pandas CSV export."""
    text = to_clean_str(value)
    if text is None:
        return None
    if re.fullmatch(r"\d+\.0+", text):
        text = text.split(".", 1)[0]
    return text


def to_sql_date(value: Any) -> Optional[str]:
    """Convert already-cleaned ISO/parseable date strings to YYYY-MM-DD or None."""
    text = to_clean_str(value)
    if text is None:
        return None
    # Fast path for standard ISO YYYY-MM-DD (or timestamp prefix)
    if re.match(r"^\d{4}-\d{2}-\d{2}", text):
        try:
            return datetime.strptime(text[:10], "%Y-%m-%d").strftime("%Y-%m-%d")
        except ValueError:
            return None
    parsed = pd.to_datetime(text, errors="coerce")
    if pd.isna(parsed):
        return None
    return parsed.strftime("%Y-%m-%d")


def to_decimal(value: Any) -> Optional[Decimal]:
    text = to_clean_str(value)
    if text is None:
        return None
    cleaned = re.sub(r"[₹,\s]", "", text)
    try:
        return Decimal(cleaned).quantize(Decimal("0.01"))
    except (InvalidOperation, ValueError):
        return None


def to_int(value: Any) -> Optional[int]:
    text = to_clean_str(value)
    if text is None:
        return None
    try:
        return int(Decimal(text))
    except (InvalidOperation, ValueError):
        return None


def check_required_files() -> bool:
    missing = [f"{k}: {p}" for k, p in EXPECTED_FILES.items() if not p.exists()]
    if missing:
        logger.error("Missing Member 2 cleaned CSV files:")
        for item in missing:
            logger.error("  - %s", item)
        return False
    return True


def read_cleaned_csv(path: Path) -> pd.DataFrame:
    return pd.read_csv(path, dtype=str, keep_default_na=True)


# ---------------------------------------------------------------------------
# Table loaders (called strictly in dependency order)
# ---------------------------------------------------------------------------

def load_customers(conn, flagged_issues: List[Dict[str, Any]]) -> Dict[str, Any]:
    path = EXPECTED_FILES["customers"]
    df = read_cleaned_csv(path)
    source_rows = len(df)
    rows: List[Tuple] = []

    seen_ids = set()
    duplicate_ids = 0
    for idx, row in df.iterrows():
        cid = to_clean_str(row.get("customer_id"))
        cname = to_clean_str(row.get("customer_name"))
        if not cid or not cname:
            flagged_issues.append({
                "table": "Customers",
                "record_id": cid or f"row_{idx + 1}",
                "issue_type": "REJECTED_MISSING_PK_OR_NAME",
                "details": f"customer_id={cid}, customer_name={cname}",
            })
            continue
        if cid in seen_ids:
            duplicate_ids += 1
            flagged_issues.append({
                "table": "Customers",
                "record_id": cid,
                "issue_type": "REJECTED_DUPLICATE_PK",
                "details": "Duplicate customer_id in customer_master.csv",
            })
            continue
        seen_ids.add(cid)

        email = to_clean_str(row.get("email"))
        mobile = to_mobile_str(row.get("mobile_number"))
        city = to_clean_str(row.get("city"))
        reg_date = to_sql_date(row.get("registration_date"))
        rows.append((cid, cname, email, mobile, city, reg_date))

    sql = """
        INSERT INTO Customers (
            customer_id, customer_name, email, mobile_number, city, registration_date
        ) VALUES (%s, %s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE
            customer_name     = VALUES(customer_name),
            email             = VALUES(email),
            mobile_number     = VALUES(mobile_number),
            city              = VALUES(city),
            registration_date = VALUES(registration_date)
    """
    cursor = conn.cursor()
    try:
        cursor.executemany(sql, rows)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()

    logger.info("Customers: source=%d | upserted=%d | rejected_dups=%d", source_rows, len(rows), duplicate_ids)
    return {
        "source_file": path.name,
        "source_rows": source_rows,
        "prepared_rows": len(rows),
        "rejected_rows": source_rows - len(rows),
    }


def load_products(conn, flagged_issues: List[Dict[str, Any]]) -> Dict[str, Any]:
    path = EXPECTED_FILES["products"]
    df = read_cleaned_csv(path)
    source_rows = len(df)
    rows: List[Tuple] = []

    seen_ids = set()
    for idx, row in df.iterrows():
        pid = to_clean_str(row.get("product_id"))
        pname = to_clean_str(row.get("product_name"))
        category = to_clean_str(row.get("category"))
        brand = to_clean_str(row.get("brand"))
        price = to_decimal(row.get("unit_price"))
        stock = to_int(row.get("stock_quantity"))

        if not pid or not pname or price is None or stock is None:
            flagged_issues.append({
                "table": "Products",
                "record_id": pid or f"row_{idx + 1}",
                "issue_type": "REJECTED_INVALID_PRODUCT_ROW",
                "details": f"name={pname}, price={price}, stock={stock}",
            })
            continue
        if pid in seen_ids:
            flagged_issues.append({
                "table": "Products",
                "record_id": pid,
                "issue_type": "REJECTED_DUPLICATE_PK",
                "details": "Duplicate product_id in product_master.csv",
            })
            continue
        seen_ids.add(pid)
        rows.append((pid, pname, category or "Unknown", brand or "Unknown", price, stock))

    sql = """
        INSERT INTO Products (
            product_id, product_name, category, brand, unit_price, stock_quantity
        ) VALUES (%s, %s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE
            product_name   = VALUES(product_name),
            category       = VALUES(category),
            brand          = VALUES(brand),
            unit_price     = VALUES(unit_price),
            stock_quantity = VALUES(stock_quantity)
    """
    cursor = conn.cursor()
    try:
        cursor.executemany(sql, rows)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()

    logger.info("Products: source=%d | upserted=%d | rejected=%d", source_rows, len(rows), source_rows - len(rows))
    return {
        "source_file": path.name,
        "source_rows": source_rows,
        "prepared_rows": len(rows),
        "rejected_rows": source_rows - len(rows),
    }


def load_orders_and_items(
    conn,
    valid_customers: set,
    valid_products: set,
    flagged_issues: List[Dict[str, Any]],
) -> Tuple[Dict[str, Any], Dict[str, Any], Dict[str, str]]:
    path = EXPECTED_FILES["orders"]
    df = read_cleaned_csv(path)
    source_rows = len(df)

    # Deduplicate on source_order_id (unified_orders.csv still has 10 duplicate pairs
    # because unified_order_id differed per row during Member 2's drop_duplicates()).
    dup_mask = df.duplicated(subset=["source_order_id"], keep="first")
    rejected_dups_df = df[dup_mask].copy()
    if not rejected_dups_df.empty:
        rejected_path = REPORTS_DIR / "rejected_order_duplicates.csv"
        rejected_dups_df.to_csv(rejected_path, index=False)
        logger.warning(
            "Orders: %d duplicate source_order_id rows rejected and saved to %s",
            len(rejected_dups_df),
            rejected_path.name,
        )
        for _, r in rejected_dups_df.iterrows():
            flagged_issues.append({
                "table": "Orders",
                "record_id": to_clean_str(r.get("unified_order_id")) or "",
                "issue_type": "REJECTED_DUPLICATE_SOURCE_ORDER_ID",
                "details": f"Duplicate source_order_id={r.get('source_order_id')}",
            })

    dedup_df = df[~dup_mask].copy()

    order_rows: List[Tuple] = []
    item_rows: List[Tuple] = []
    source_to_order_id: Dict[str, str] = {}

    for idx, row in dedup_df.iterrows():
        order_id = to_clean_str(row.get("unified_order_id"))
        source_order_id = to_clean_str(row.get("source_order_id"))
        source_system = to_clean_str(row.get("source_system"))
        order_status = to_clean_str(row.get("order_status"))

        if not order_id or not source_order_id:
            flagged_issues.append({
                "table": "Orders",
                "record_id": order_id or f"row_{idx + 1}",
                "issue_type": "REJECTED_MISSING_ORDER_ID",
                "details": f"order_id={order_id}, source_order_id={source_order_id}",
            })
            continue

        # Validate customer FK (preserve order with NULL if missing/invalid)
        raw_cust_id = to_clean_str(row.get("customer_id"))
        if raw_cust_id is None:
            cust_id = None
            flagged_issues.append({
                "table": "Orders",
                "record_id": order_id,
                "issue_type": "FLAGGED_MISSING_CUSTOMER_ID",
                "details": f"source_order_id={source_order_id}, mobile_raw={to_mobile_str(row.get('customer_mobile_raw'))}",
            })
        elif raw_cust_id not in valid_customers:
            cust_id = None
            flagged_issues.append({
                "table": "Orders",
                "record_id": order_id,
                "issue_type": "FLAGGED_INVALID_CUSTOMER_FK",
                "details": f"source_order_id={source_order_id}, unknown customer_id={raw_cust_id} set to NULL",
            })
        else:
            cust_id = raw_cust_id

        mobile_raw = to_mobile_str(row.get("customer_mobile_raw"))
        order_date = to_sql_date(row.get("order_date"))

        order_rows.append((
            order_id,
            source_order_id,
            cust_id,
            mobile_raw,
            order_date,
            order_status or "Unknown",
            source_system or "Unknown",
        ))
        source_to_order_id[source_order_id] = order_id

        # Build corresponding Order_Items row (1 line item per unified_order row)
        raw_prod_id = to_clean_str(row.get("product_id"))
        src_prod_code = to_clean_str(row.get("source_product_code")) or raw_prod_id or "UNKNOWN"

        if raw_prod_id is None:
            prod_id = None
            flagged_issues.append({
                "table": "Order_Items",
                "record_id": f"OI-{order_id}-1",
                "issue_type": "FLAGGED_UNMAPPED_PRODUCT_ID",
                "details": f"order_id={order_id}, source_product_code={src_prod_code}, product_id is NULL",
            })
        elif raw_prod_id not in valid_products:
            prod_id = None
            flagged_issues.append({
                "table": "Order_Items",
                "record_id": f"OI-{order_id}-1",
                "issue_type": "FLAGGED_INVALID_PRODUCT_FK",
                "details": f"order_id={order_id}, unknown product_id={raw_prod_id} set to NULL (source_product_code={src_prod_code} preserved)",
            })
        else:
            prod_id = raw_prod_id

        qty = to_int(row.get("quantity"))
        unit_price = to_decimal(row.get("unit_price"))
        if qty is None or unit_price is None:
            flagged_issues.append({
                "table": "Order_Items",
                "record_id": f"OI-{order_id}-1",
                "issue_type": "REJECTED_INVALID_NUMERIC",
                "details": f"order_id={order_id}, quantity={qty}, unit_price={unit_price}",
            })
            continue

        if qty <= 0:
            flagged_issues.append({
                "table": "Order_Items",
                "record_id": f"OI-{order_id}-1",
                "issue_type": "FLAGGED_NON_POSITIVE_QUANTITY",
                "details": f"order_id={order_id}, source_order_id={source_order_id}, quantity={qty} preserved for reporting",
            })

        item_rows.append((
            f"OI-{order_id}-1",
            order_id,
            1,
            prod_id,
            src_prod_code,
            qty,
            unit_price,
        ))

    orders_sql = """
        INSERT INTO Orders (
            order_id, source_order_id, customer_id, customer_mobile_raw,
            order_date, order_status, source_system
        ) VALUES (%s, %s, %s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE
            customer_id         = VALUES(customer_id),
            customer_mobile_raw = VALUES(customer_mobile_raw),
            order_date          = VALUES(order_date),
            order_status        = VALUES(order_status),
            source_system       = VALUES(source_system)
    """
    items_sql = """
        INSERT INTO Order_Items (
            order_item_id, order_id, line_number, product_id,
            source_product_code, quantity, unit_price
        ) VALUES (%s, %s, %s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE
            product_id          = VALUES(product_id),
            source_product_code = VALUES(source_product_code),
            quantity            = VALUES(quantity),
            unit_price          = VALUES(unit_price)
    """

    cursor = conn.cursor()
    try:
        cursor.executemany(orders_sql, order_rows)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()

    cursor = conn.cursor()
    try:
        cursor.executemany(items_sql, item_rows)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()

    logger.info(
        "Orders: source=%d | upserted=%d | rejected_dups=%d",
        source_rows,
        len(order_rows),
        len(rejected_dups_df),
    )
    logger.info(
        "Order_Items: source=%d (dedup) | upserted=%d | rejected=%d",
        len(dedup_df),
        len(item_rows),
        len(dedup_df) - len(item_rows),
    )
    return (
        {
            "source_file": path.name,
            "source_rows": source_rows,
            "prepared_rows": len(order_rows),
            "rejected_rows": len(rejected_dups_df),
        },
        {
            "source_file": path.name,
            "source_rows": len(dedup_df),
            "prepared_rows": len(item_rows),
            "rejected_rows": len(dedup_df) - len(item_rows),
        },
        source_to_order_id,
    )


def load_payments(
    conn,
    source_to_order_id: Dict[str, str],
    flagged_issues: List[Dict[str, Any]],
) -> Dict[str, Any]:
    path = EXPECTED_FILES["payments"]
    df = read_cleaned_csv(path)
    source_rows = len(df)
    rows: List[Tuple] = []
    orphan_count = 0

    for idx, row in df.iterrows():
        payment_id = to_clean_str(row.get("payment_id"))
        order_ref = to_clean_str(row.get("order_reference"))
        payment_date = to_sql_date(row.get("payment_date"))
        payment_method = to_clean_str(row.get("payment_method"))
        payment_amount = to_decimal(row.get("payment_amount"))
        payment_status = to_clean_str(row.get("payment_status"))

        if not payment_id or not order_ref or payment_amount is None:
            flagged_issues.append({
                "table": "Payments",
                "record_id": payment_id or f"row_{idx + 1}",
                "issue_type": "REJECTED_INVALID_PAYMENT_ROW",
                "details": f"order_reference={order_ref}, amount={payment_amount}",
            })
            continue

        order_id = source_to_order_id.get(order_ref)
        if order_id is None:
            orphan_count += 1
            flagged_issues.append({
                "table": "Payments",
                "record_id": payment_id,
                "issue_type": "FLAGGED_ORPHAN_PAYMENT",
                "details": f"order_reference={order_ref} has no matching Order; preserved with order_id=NULL",
            })

        rows.append((
            payment_id,
            order_id,
            order_ref,
            payment_date,
            payment_method or "Unknown",
            payment_amount,
            payment_status or "Unknown",
        ))

    sql = """
        INSERT INTO Payments (
            payment_id, order_id, order_reference, payment_date,
            payment_method, payment_amount, payment_status
        ) VALUES (%s, %s, %s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE
            order_id        = VALUES(order_id),
            order_reference = VALUES(order_reference),
            payment_date    = VALUES(payment_date),
            payment_method  = VALUES(payment_method),
            payment_amount  = VALUES(payment_amount),
            payment_status  = VALUES(payment_status)
    """
    cursor = conn.cursor()
    try:
        cursor.executemany(sql, rows)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()

    logger.info(
        "Payments: source=%d | upserted=%d | matched=%d | orphan_preserved=%d",
        source_rows,
        len(rows),
        len(rows) - orphan_count,
        orphan_count,
    )
    return {
        "source_file": path.name,
        "source_rows": source_rows,
        "prepared_rows": len(rows),
        "rejected_rows": source_rows - len(rows),
        "orphan_preserved": orphan_count,
    }


def load_deliveries(
    conn,
    source_to_order_id: Dict[str, str],
    flagged_issues: List[Dict[str, Any]],
) -> Dict[str, Any]:
    path = EXPECTED_FILES["deliveries"]
    df = read_cleaned_csv(path)
    source_rows = len(df)
    rows: List[Tuple] = []
    orphan_count = 0

    for idx, row in df.iterrows():
        delivery_id = to_clean_str(row.get("delivery_id"))
        order_ref = to_clean_str(row.get("order_reference"))
        courier = to_clean_str(row.get("courier_partner"))
        dispatch_date = to_sql_date(row.get("dispatch_date"))
        delivery_date = to_sql_date(row.get("delivery_date"))
        delivery_status = to_clean_str(row.get("delivery_status"))

        if not delivery_id or not order_ref:
            flagged_issues.append({
                "table": "Deliveries",
                "record_id": delivery_id or f"row_{idx + 1}",
                "issue_type": "REJECTED_INVALID_DELIVERY_ROW",
                "details": f"order_reference={order_ref}",
            })
            continue

        order_id = source_to_order_id.get(order_ref)
        if order_id is None:
            orphan_count += 1
            flagged_issues.append({
                "table": "Deliveries",
                "record_id": delivery_id,
                "issue_type": "FLAGGED_ORPHAN_DELIVERY",
                "details": f"order_reference={order_ref} has no matching Order; preserved with order_id=NULL",
            })

        rows.append((
            delivery_id,
            order_id,
            order_ref,
            courier or "Unknown",
            dispatch_date,
            delivery_date,
            delivery_status or "Unknown",
        ))

    sql = """
        INSERT INTO Deliveries (
            delivery_id, order_id, order_reference, courier_partner,
            dispatch_date, delivery_date, delivery_status
        ) VALUES (%s, %s, %s, %s, %s, %s, %s)
        ON DUPLICATE KEY UPDATE
            order_id        = VALUES(order_id),
            order_reference = VALUES(order_reference),
            courier_partner = VALUES(courier_partner),
            dispatch_date   = VALUES(dispatch_date),
            delivery_date   = VALUES(delivery_date),
            delivery_status = VALUES(delivery_status)
    """
    cursor = conn.cursor()
    try:
        cursor.executemany(sql, rows)
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()

    logger.info(
        "Deliveries: source=%d | upserted=%d | matched=%d | orphan_preserved=%d",
        source_rows,
        len(rows),
        len(rows) - orphan_count,
        orphan_count,
    )
    return {
        "source_file": path.name,
        "source_rows": source_rows,
        "prepared_rows": len(rows),
        "rejected_rows": source_rows - len(rows),
        "orphan_preserved": orphan_count,
    }


def fetch_existing_keys(conn, table: str, pk_col: str) -> set:
    cursor = conn.cursor()
    try:
        cursor.execute(f"SELECT `{pk_col}` FROM `{table}`")
        return {row[0] for row in cursor.fetchall()}
    finally:
        cursor.close()


def main() -> int:
    cfg = get_db_config()
    logger.info("=== ShopSphere Data Loader Started (target DB: %s) ===", cfg.database)

    if not check_required_files():
        return 1

    flagged_issues: List[Dict[str, Any]] = []
    summary: Dict[str, Any] = {
        "database": cfg.database,
        "loaded_at": datetime.now().isoformat(timespec="seconds"),
        "tables": {},
    }

    try:
        conn = get_connection(include_database=True)
    except Exception as exc:
        logger.error("Could not connect to database '%s': %s", cfg.database, exc)
        return 1

    try:
        # Dependency order:
        # 1. Customers -> 2. Products -> 3. Orders -> 4. Order_Items -> 5. Payments -> 6. Deliveries
        summary["tables"]["Customers"] = load_customers(conn, flagged_issues)
        summary["tables"]["Products"] = load_products(conn, flagged_issues)

        valid_customers = fetch_existing_keys(conn, "Customers", "customer_id")
        valid_products = fetch_existing_keys(conn, "Products", "product_id")

        orders_meta, items_meta, source_to_order_id = load_orders_and_items(
            conn, valid_customers, valid_products, flagged_issues
        )
        summary["tables"]["Orders"] = orders_meta
        summary["tables"]["Order_Items"] = items_meta

        summary["tables"]["Payments"] = load_payments(conn, source_to_order_id, flagged_issues)
        summary["tables"]["Deliveries"] = load_deliveries(conn, source_to_order_id, flagged_issues)

        # Verify final live counts inside MySQL
        cursor = conn.cursor()
        db_counts = {}
        for tbl in ["Customers", "Products", "Orders", "Order_Items", "Payments", "Deliveries"]:
            cursor.execute(f"SELECT COUNT(*) FROM `{tbl}`")
            db_counts[tbl] = int(cursor.fetchone()[0])
            summary["tables"][tbl]["db_row_count"] = db_counts[tbl]
        cursor.close()

        logger.info("=== Final Database Row Counts ===")
        for tbl, cnt in db_counts.items():
            logger.info("  %-12s : %d", tbl, cnt)

    except Exception as exc:
        logger.exception("Data loading failed: %s", exc)
        return 1
    finally:
        conn.close()

    # Export flagged & rejected records audit CSV
    issues_path = REPORTS_DIR / "flagged_and_rejected_records.csv"
    pd.DataFrame(
        flagged_issues,
        columns=["table", "record_id", "issue_type", "details"],
    ).to_csv(issues_path, index=False)
    summary["flagged_issue_count"] = len(flagged_issues)
    summary["flagged_issues_file"] = issues_path.name

    summary_path = REPORTS_DIR / "load_summary.json"
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")

    logger.info("Flagged/rejected audit log saved: %s (%d entries)", issues_path.name, len(flagged_issues))
    logger.info("Load summary saved: %s", summary_path.name)
    logger.info("=== ShopSphere Data Loader Completed Successfully ===")
    return 0


if __name__ == "__main__":
    sys.exit(main())
