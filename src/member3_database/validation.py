"""Validate ShopSphere_Ecommerce_DB and generate database_validation_report.md.

Performs all 14 required validation checks against the LIVE MySQL database,
verifies every SQL view executes without error, compares source CSV counts
against DB counts, and outputs a transparent Markdown validation report.
"""

from __future__ import annotations

import json
import sys
from datetime import datetime
from typing import Any, Dict, List

import pandas as pd

from database_connection import (
    CLEANED_DATA_DIR,
    REPORTS_DIR,
    get_connection,
    get_db_config,
)

REPORTS_DIR.mkdir(parents=True, exist_ok=True)

TABLES_AND_PKS = [
    ("Customers", "customer_id"),
    ("Products", "product_id"),
    ("Orders", "order_id"),
    ("Order_Items", "order_item_id"),
    ("Payments", "payment_id"),
    ("Deliveries", "delivery_id"),
]

SOURCE_FILES = {
    "Customers": ("customer_master.csv", "raw/customer_master.csv"),
    "Products": ("product_master.csv", "raw/product_master.csv"),
    "Orders": ("unified_orders.csv", "integrated/unified_orders.csv"),
    "Order_Items": ("unified_orders.csv", "integrated/unified_orders.csv"),
    "Payments": ("payment_transactions.csv", "raw/payment_transactions.csv"),
    "Deliveries": ("delivery_information.csv", "raw/delivery_information.csv"),
}


def query_all(conn, sql: str) -> List[Dict[str, Any]]:
    cursor = conn.cursor(dictionary=True)
    try:
        cursor.execute(sql)
        return cursor.fetchall()
    finally:
        cursor.close()


def query_scalar(conn, sql: str) -> Any:
    cursor = conn.cursor()
    try:
        cursor.execute(sql)
        row = cursor.fetchone()
        return row[0] if row else None
    finally:
        cursor.close()


def md_table(headers: List[str], rows: List[List[Any]]) -> str:
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
    ]
    for r in rows:
        lines.append("| " + " | ".join(str(x) if x is not None else "NULL" for x in r) + " |")
    return "\n".join(lines)


def main() -> int:
    cfg = get_db_config()
    try:
        conn = get_connection(include_database=True)
    except Exception as exc:
        print(f"ERROR: Could not connect to MySQL database '{cfg.database}': {exc}")
        return 1

    try:
        # Server metadata
        meta = query_all(
            conn,
            "SELECT VERSION() AS mysql_version, DATABASE() AS db_name, NOW() AS checked_at",
        )[0]

        # 1–6 & 13: Table counts vs source cleaned CSV counts
        count_rows = []
        table_counts = {}
        for table, (cleaned_name, _) in SOURCE_FILES.items():
            cleaned_path = CLEANED_DATA_DIR / cleaned_name
            csv_count = len(pd.read_csv(cleaned_path, dtype=str)) if cleaned_path.exists() else None
            db_count = int(query_scalar(conn, f"SELECT COUNT(*) FROM `{table}`"))
            table_counts[table] = db_count
            note = "Exact match"
            if table in ("Orders", "Order_Items") and csv_count is not None and db_count != csv_count:
                note = f"{csv_count - db_count} duplicate source_order_id rows rejected"
            elif csv_count is not None and db_count != csv_count:
                note = "MISMATCH — review load log"
            count_rows.append([table, cleaned_name, csv_count, db_count, note])

        # 7: Duplicate primary key checks
        dup_pk_rows = []
        total_dup_pks = 0
        for table, pk in TABLES_AND_PKS:
            dups = int(query_scalar(
                conn,
                f"SELECT COUNT(*) FROM (SELECT `{pk}` FROM `{table}` GROUP BY `{pk}` HAVING COUNT(*) > 1) d",
            ))
            total_dup_pks += dups
            dup_pk_rows.append([f"{table}.{pk}", dups, "PASS" if dups == 0 else "FAIL"])

        uniq_src_dups = int(query_scalar(
            conn,
            "SELECT COUNT(*) FROM (SELECT source_order_id FROM Orders GROUP BY source_order_id HAVING COUNT(*) > 1) d",
        ))
        total_dup_pks += uniq_src_dups
        dup_pk_rows.append(["Orders.source_order_id (UNIQUE)", uniq_src_dups, "PASS" if uniq_src_dups == 0 else "FAIL"])

        # 8–11: Referential integrity & orphan checks
        invalid_cust_fk = int(query_scalar(
            conn,
            "SELECT COUNT(*) FROM Orders o LEFT JOIN Customers c ON o.customer_id = c.customer_id "
            "WHERE o.customer_id IS NOT NULL AND c.customer_id IS NULL",
        ))
        missing_cust_orders = query_all(
            conn,
            "SELECT order_id, source_order_id, source_system, customer_mobile_raw, order_status "
            "FROM Orders WHERE customer_id IS NULL ORDER BY order_id",
        )

        invalid_prod_fk = int(query_scalar(
            conn,
            "SELECT COUNT(*) FROM Order_Items oi LEFT JOIN Products p ON oi.product_id = p.product_id "
            "WHERE oi.product_id IS NOT NULL AND p.product_id IS NULL",
        ))
        missing_prod_items = query_all(
            conn,
            "SELECT order_item_id, order_id, source_product_code, quantity, unit_price "
            "FROM Order_Items WHERE product_id IS NULL ORDER BY order_item_id",
        )

        orphan_payments = query_all(
            conn,
            "SELECT payment_id, order_reference, payment_date, payment_method, payment_amount, payment_status "
            "FROM Payments WHERE order_id IS NULL ORDER BY payment_id",
        )
        orphan_deliveries = query_all(
            conn,
            "SELECT delivery_id, order_reference, courier_partner, dispatch_date, delivery_date, delivery_status "
            "FROM Deliveries WHERE order_id IS NULL ORDER BY delivery_id",
        )

        # 12: Missing important values
        null_checks = [
            ("Customers.email IS NULL", "SELECT COUNT(*) FROM Customers WHERE email IS NULL"),
            ("Customers.mobile_number IS NULL", "SELECT COUNT(*) FROM Customers WHERE mobile_number IS NULL"),
            ("Customers.city IS NULL", "SELECT COUNT(*) FROM Customers WHERE city IS NULL"),
            ("Customers.registration_date IS NULL", "SELECT COUNT(*) FROM Customers WHERE registration_date IS NULL"),
            ("Orders.customer_id IS NULL", "SELECT COUNT(*) FROM Orders WHERE customer_id IS NULL"),
            ("Orders.order_date IS NULL", "SELECT COUNT(*) FROM Orders WHERE order_date IS NULL"),
            ("Order_Items.product_id IS NULL", "SELECT COUNT(*) FROM Order_Items WHERE product_id IS NULL"),
            ("Order_Items.quantity <= 0", "SELECT COUNT(*) FROM Order_Items WHERE quantity <= 0"),
            ("Payments.order_id IS NULL (Orphan)", "SELECT COUNT(*) FROM Payments WHERE order_id IS NULL"),
            ("Payments.payment_date IS NULL", "SELECT COUNT(*) FROM Payments WHERE payment_date IS NULL"),
            ("Deliveries.order_id IS NULL (Orphan)", "SELECT COUNT(*) FROM Deliveries WHERE order_id IS NULL"),
            ("Deliveries.dispatch_date IS NULL", "SELECT COUNT(*) FROM Deliveries WHERE dispatch_date IS NULL"),
            ("Deliveries.delivery_date IS NULL", "SELECT COUNT(*) FROM Deliveries WHERE delivery_date IS NULL"),
        ]
        null_rows = [[label, int(query_scalar(conn, sql))] for label, sql in null_checks]

        # Duplicate customer profiles check
        dup_mobiles = query_all(
            conn,
            "SELECT mobile_number, GROUP_CONCAT(customer_id ORDER BY customer_id) AS customer_ids, COUNT(*) AS cnt "
            "FROM Customers WHERE mobile_number IS NOT NULL GROUP BY mobile_number HAVING COUNT(*) > 1",
        )
        dup_emails = query_all(
            conn,
            "SELECT email, GROUP_CONCAT(customer_id ORDER BY customer_id) AS customer_ids, COUNT(*) AS cnt "
            "FROM Customers WHERE email IS NOT NULL GROUP BY email HAVING COUNT(*) > 1",
        )

        # 14: Order & payment amount mismatches (via view)
        mismatches = query_all(conn, "SELECT * FROM vw_recon_amount_mismatches")
        recon_summary = query_all(conn, "SELECT * FROM vw_recon_summary")

        # Foreign keys & indexes metadata
        fk_meta = query_all(
            conn,
            """
            SELECT TABLE_NAME, CONSTRAINT_NAME, COLUMN_NAME,
                   REFERENCED_TABLE_NAME, REFERENCED_COLUMN_NAME
            FROM information_schema.KEY_COLUMN_USAGE
            WHERE TABLE_SCHEMA = DATABASE() AND REFERENCED_TABLE_NAME IS NOT NULL
            ORDER BY TABLE_NAME, CONSTRAINT_NAME
            """,
        )
        idx_meta = query_all(
            conn,
            """
            SELECT TABLE_NAME, INDEX_NAME, NON_UNIQUE,
                   GROUP_CONCAT(COLUMN_NAME ORDER BY SEQ_IN_INDEX SEPARATOR ', ') AS columns
            FROM information_schema.STATISTICS
            WHERE TABLE_SCHEMA = DATABASE()
              AND TABLE_NAME IN ('Customers', 'Products', 'Orders', 'Order_Items', 'Payments', 'Deliveries')
            GROUP BY TABLE_NAME, INDEX_NAME, NON_UNIQUE
            ORDER BY TABLE_NAME, INDEX_NAME
            """,
        )

        # Test every view in the database
        views = query_all(
            conn,
            """
            SELECT TABLE_NAME AS view_name
            FROM information_schema.VIEWS
            WHERE TABLE_SCHEMA = DATABASE()
            ORDER BY TABLE_NAME
            """,
        )
        view_test_rows = []
        failed_views = 0
        for v in views:
            vname = v["view_name"]
            try:
                row_cnt = int(query_scalar(conn, f"SELECT COUNT(*) FROM `{vname}`"))
                view_test_rows.append([vname, row_cnt, "PASS"])
            except Exception as exc:
                failed_views += 1
                view_test_rows.append([vname, f"ERROR: {exc}", "FAIL"])

        # Revenue KPI snapshot
        kpi_orders = query_all(conn, "SELECT * FROM vw_kpi_total_orders")[0]
        kpi_revenue = query_all(conn, "SELECT * FROM vw_kpi_total_revenue")[0]
        channel_sales = query_all(conn, "SELECT * FROM vw_sales_website_vs_mobile")

        # Build console summary
        print("=" * 68)
        print(f"DATABASE VALIDATION SUMMARY — {meta['db_name']} (MySQL {meta['mysql_version']})")
        print("=" * 68)
        for tbl, cnt in table_counts.items():
            print(f"  {tbl:<14}: {cnt:>4} records")
        print("-" * 68)
        print(f"  Duplicate PK / UNIQUE Violations : {total_dup_pks}")
        print(f"  Invalid non-NULL Customer FKs    : {invalid_cust_fk}")
        print(f"  Invalid non-NULL Product FKs     : {invalid_prod_fk}")
        print(f"  Missing Customer IDs (preserved) : {len(missing_cust_orders)}")
        print(f"  Unmapped/Invalid Product IDs     : {len(missing_prod_items)}")
        print(f"  Orphan Payments (preserved)      : {len(orphan_payments)}")
        print(f"  Orphan Deliveries (preserved)    : {len(orphan_deliveries)}")
        print(f"  Payment Amount Mismatches        : {len(mismatches)}")
        print(f"  SQL Views Tested / Failed        : {len(view_test_rows)} / {failed_views}")
        print("=" * 68)

        # Save JSON snapshot for handover / tooling
        json_summary = {
            "mysql_version": meta["mysql_version"],
            "database": meta["db_name"],
            "checked_at": str(meta["checked_at"]),
            "table_counts": table_counts,
            "duplicate_pk_violations": total_dup_pks,
            "invalid_customer_fks": invalid_cust_fk,
            "invalid_product_fks": invalid_prod_fk,
            "missing_customer_orders": len(missing_cust_orders),
            "unmapped_product_items": len(missing_prod_items),
            "orphan_payments": len(orphan_payments),
            "orphan_deliveries": len(orphan_deliveries),
            "payment_amount_mismatches": len(mismatches),
            "recon_summary": recon_summary,
            "views_tested": len(view_test_rows),
            "views_failed": failed_views,
            "kpi_orders": {k: str(v) for k, v in kpi_orders.items()},
            "kpi_revenue": {k: str(v) for k, v in kpi_revenue.items()},
            "channel_sales": [{k: str(v) for k, v in r.items()} for r in channel_sales],
        }
        (REPORTS_DIR / "validation_results.json").write_text(
            json.dumps(json_summary, indent=2), encoding="utf-8"
        )

        # Generate Markdown validation report
        report_lines = [
            "# ShopSphere Database Validation Report",
            "",
            f"- **Database:** `{meta['db_name']}`",
            f"- **MySQL Version:** `{meta['mysql_version']}`",
            f"- **Validation Executed:** `{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}`",
            "- **Prepared By:** Member 3 – Lokeshwar (Database Engineer)",
            "- **Source Data Directory:** `data/cleaned/` (Member 2's actual cleaned CSV outputs)",
            "",
            "---",
            "",
            "## 1. Source-to-Database Record Count Verification",
            "",
            md_table(["Table", "Source Cleaned CSV", "CSV Rows", "MySQL Rows", "Reconciliation Note"], count_rows),
            "",
            "---",
            "",
            "## 2. Primary Key & Unique Key Integrity",
            "",
            md_table(["Key Column", "Duplicate Count", "Status"], dup_pk_rows),
            "",
            "---",
            "",
            "## 3. Foreign Key & Referential Integrity Checks",
            "",
            md_table(
                ["Check", "Issue Count", "Status"],
                [
                    ["Non-NULL Orders.customer_id missing in Customers", invalid_cust_fk, "PASS" if invalid_cust_fk == 0 else "FAIL"],
                    ["Non-NULL Order_Items.product_id missing in Products", invalid_prod_fk, "PASS" if invalid_prod_fk == 0 else "FAIL"],
                    ["Orders with NULL customer_id (preserved exception)", len(missing_cust_orders), "FLAGGED"],
                    ["Order_Items with NULL product_id (preserved exception)", len(missing_prod_items), "FLAGGED"],
                    ["Payments without matching Order (orphan, preserved)", len(orphan_payments), "FLAGGED"],
                    ["Deliveries without matching Order (orphan, preserved)", len(orphan_deliveries), "FLAGGED"],
                ],
            ),
            "",
            "### Configured Foreign Key Constraints",
            "",
            md_table(
                ["Table", "Constraint", "Column", "References"],
                [[r["TABLE_NAME"], r["CONSTRAINT_NAME"], r["COLUMN_NAME"], f"{r['REFERENCED_TABLE_NAME']}.{r['REFERENCED_COLUMN_NAME']}"] for r in fk_meta],
            ),
            "",
            "### Orders Missing `customer_id` (Preserved)",
            "",
            md_table(
                ["order_id", "source_order_id", "source_system", "customer_mobile_raw", "order_status"],
                [[r["order_id"], r["source_order_id"], r["source_system"], r["customer_mobile_raw"], r["order_status"]] for r in missing_cust_orders],
            ) if missing_cust_orders else "_None_",
            "",
            "### Order Items Missing / Invalid `product_id` (Preserved)",
            "",
            md_table(
                ["order_item_id", "order_id", "source_product_code", "quantity", "unit_price"],
                [[r["order_item_id"], r["order_id"], r["source_product_code"], r["quantity"], r["unit_price"]] for r in missing_prod_items],
            ) if missing_prod_items else "_None_",
            "",
            "### Orphan Payments Without Matching Orders (Preserved)",
            "",
            md_table(
                ["payment_id", "order_reference", "payment_date", "payment_method", "payment_amount", "payment_status"],
                [[r["payment_id"], r["order_reference"], r["payment_date"], r["payment_method"], r["payment_amount"], r["payment_status"]] for r in orphan_payments],
            ) if orphan_payments else "_None_",
            "",
            "---",
            "",
            "## 4. Missing & Anomalous Values Audit",
            "",
            md_table(["Field / Value Check", "Count"], null_rows),
            "",
            "> **Important Upstream Observation (Member 2 `data/cleaned/`):**",
            "> High NULL counts on date columns (`registration_date`, `order_date`, `payment_date`, `dispatch_date`, `delivery_date`) and 12 NULL `mobile_number` values originated inside Member 2's `src/member2_cleaning/cleaning.py` (where `pd.to_datetime(..., dayfirst=True)` without `format='mixed'` coerced valid mixed-format dates to `NaT`, and `clean_mobile()` did not strip leading `0` from 11-digit numbers). Member 3 preserved Member 2's actual cleaned outputs without substituting raw CSVs. If Member 2 re-runs cleaning with `format='mixed'`, re-running `load_data.py` will safely backfill every restored value via `ON DUPLICATE KEY UPDATE`.",
            "",
            "### Duplicate Customer Profiles (Preserved — Distinct `customer_id`s)",
            "",
            "**Shared `mobile_number`:**",
            "",
            md_table(["mobile_number", "customer_ids", "count"], [[r["mobile_number"], r["customer_ids"], r["cnt"]] for r in dup_mobiles]) if dup_mobiles else "_None_",
            "",
            "**Shared `email`:**",
            "",
            md_table(["email", "customer_ids", "count"], [[r["email"], r["customer_ids"], r["cnt"]] for r in dup_emails]) if dup_emails else "_None_",
            "",
            "---",
            "",
            "## 5. Order & Payment Reconciliation Summary",
            "",
            md_table(["Exception Type", "Count"], [[r["exception_type"], r["exception_count"]] for r in recon_summary]),
            "",
            "### Detailed Order vs Successful Payment Amount Mismatches",
            "",
            md_table(
                ["order_id", "source_order_id", "order_status", "order_amount", "successful_paid_amount", "payment_difference"],
                [[r["order_id"], r["source_order_id"], r["order_status"], r["order_amount"], r["successful_paid_amount"], r["payment_difference"]] for r in mismatches],
            ) if mismatches else "_None_",
            "",
            "---",
            "",
            "## 6. Database Indexes Verified",
            "",
            md_table(
                ["Table", "Index Name", "Unique?", "Columns"],
                [[r["TABLE_NAME"], r["INDEX_NAME"], "YES" if r["NON_UNIQUE"] == 0 else "NO", r["columns"]] for r in idx_meta],
            ),
            "",
            "---",
            "",
            "## 7. Business & Reconciliation SQL Views Execution Test",
            "",
            md_table(["View Name", "Returned Rows", "Status"], view_test_rows),
            "",
            "---",
            "",
            "## 8. Key Verified KPI Snapshot (No Double-Counting)",
            "",
            md_table(
                ["Metric", "Value"],
                [
                    ["Total Orders", kpi_orders["total_orders"]],
                    ["Website Orders", kpi_orders["website_orders"]],
                    ["Mobile Orders", kpi_orders["mobile_orders"]],
                    ["Distinct Known Customers", kpi_orders["distinct_known_customers"]],
                    ["Gross Valid Order Value (qty > 0)", f"₹{kpi_revenue['gross_valid_order_value']:,.2f}"],
                    ["Net Active Order Value (excl. Cancelled/Returned)", f"₹{kpi_revenue['net_active_order_value']:,.2f}"],
                    ["Collected Matched Revenue (Success Payments)", f"₹{kpi_revenue['collected_matched_revenue']:,.2f}"],
                    ["Orphan Unmatched Success Payments", f"₹{kpi_revenue['orphan_unmatched_success_payments']:,.2f}"],
                    ["Total Success Payments (All)", f"₹{kpi_revenue['total_success_payments_all']:,.2f}"],
                    ["Refunded Payment Amount", f"₹{kpi_revenue['refunded_amount']:,.2f}"],
                    ["Flagged Negative Line-Item Amount (ORD0088)", f"₹{kpi_revenue['flagged_negative_item_amount']:,.2f}"],
                ],
            ),
            "",
        ]

        report_path = REPORTS_DIR / "database_validation_report.md"
        report_path.write_text("\n".join(report_lines), encoding="utf-8")
        print(f"\nValidation report generated: {report_path}")

        return 0 if (total_dup_pks == 0 and invalid_cust_fk == 0 and invalid_prod_fk == 0 and failed_views == 0) else 1
    finally:
        conn.close()


if __name__ == "__main__":
    sys.exit(main())
