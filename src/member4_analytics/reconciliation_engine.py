"""ShopSphere Order Reconciliation Engine (Member 4 – Data Analyst).

Connects to live ShopSphere_Ecommerce_DB, executes all 6 SQL reconciliation
checks from reconciliation_engine.sql, deduplicates issue entries, prints a
verified summary, and exports:
  - reports/reconciliation_report.csv
  - reports/reconciliation_summary.csv
  - reports/reconciliation_summary.json
"""

from __future__ import annotations

import json
import sys
from datetime import datetime
from typing import Any, Dict, List

import pandas as pd

from database_connection import (
    MODULE_DIR,
    REPORTS_DIR,
    get_connection,
    query_df,
    query_scalar,
    split_sql_statements,
)

REPORTS_DIR.mkdir(parents=True, exist_ok=True)
RECON_SQL_PATH = MODULE_DIR / "reconciliation_engine.sql"


def run_reconciliation(conn=None) -> Dict[str, Any]:
    """Execute all 6 reconciliation checks and return structured outputs."""
    own_conn = conn is None
    if own_conn:
        conn = get_connection()

    try:
        sql_text = RECON_SQL_PATH.read_text(encoding="utf-8")
        statements = [
            s for s in split_sql_statements(sql_text)
            if not s.upper().startswith("USE ")
        ]
        if len(statements) != 6:
            raise ValueError(
                f"Expected 6 reconciliation SELECT statements, found {len(statements)}"
            )

        total_orders_checked = int(query_scalar(conn, "SELECT COUNT(*) FROM Orders"))
        total_payments_checked = int(query_scalar(conn, "SELECT COUNT(*) FROM Payments"))
        total_deliveries_checked = int(query_scalar(conn, "SELECT COUNT(*) FROM Deliveries"))

        frames: List[pd.DataFrame] = []
        counts_by_code: Dict[str, int] = {}
        labels_by_code: Dict[str, str] = {}

        check_keys = [
            ("ISSUE_1_ORDER_WITHOUT_PAYMENT", "Orders Without Payment Records"),
            ("ISSUE_2_ORPHAN_PAYMENT", "Payments Without Matching Orders"),
            ("ISSUE_3_AMOUNT_MISMATCH", "Order / Payment Amount Mismatches"),
            ("ISSUE_4_CANCELLED_PAID", "Cancelled Orders With Successful Payments"),
            ("ISSUE_5_PAID_NO_DELIVERY", "Paid Orders Without Delivery Records"),
            ("ISSUE_6_CANCELLED_DELIVERED", "Cancelled Orders Marked As Delivered"),
        ]

        for (code, label), stmt in zip(check_keys, statements):
            df = query_df(conn, stmt)
            # Defensive deduplication per check
            if not df.empty:
                df = df.drop_duplicates(
                    subset=["issue_code", "order_id", "source_order_id", "payment_id", "delivery_id"]
                ).copy()
            counts_by_code[code] = int(len(df))
            labels_by_code[code] = label
            if not df.empty:
                frames.append(df)

        if frames:
            report_df = pd.concat(frames, ignore_index=True)
            report_df.insert(0, "issue_id", [f"REC-{i:04d}" for i in range(1, len(report_df) + 1)])
        else:
            report_df = pd.DataFrame(columns=[
                "issue_id", "issue_code", "issue_category", "order_id", "source_order_id",
                "payment_id", "delivery_id", "source_system", "order_status", "payment_status",
                "delivery_status", "order_amount", "payment_amount", "amount_difference",
                "severity", "reconciliation_status", "issue_description",
            ])

        # Also cross-check against Member 3's SQL reconciliation views
        view_check_df = query_df(conn, "SELECT * FROM vw_recon_summary")

        # Unique affected orders (excluding orphan payments which have NULL order_id)
        unique_affected_orders = int(
            report_df["order_id"].dropna().nunique()
        ) if not report_df.empty else 0

        summary_rows = [
            {"metric": "Total Orders Checked", "count": total_orders_checked},
            {"metric": "Total Payments Checked", "count": total_payments_checked},
            {"metric": "Total Deliveries Checked", "count": total_deliveries_checked},
            {"metric": "Orders Without Payment Records", "count": counts_by_code["ISSUE_1_ORDER_WITHOUT_PAYMENT"]},
            {"metric": "Payments Without Matching Orders", "count": counts_by_code["ISSUE_2_ORPHAN_PAYMENT"]},
            {"metric": "Order / Payment Amount Mismatches", "count": counts_by_code["ISSUE_3_AMOUNT_MISMATCH"]},
            {"metric": "Cancelled Orders With Successful Payments", "count": counts_by_code["ISSUE_4_CANCELLED_PAID"]},
            {"metric": "Paid Orders Without Delivery Records", "count": counts_by_code["ISSUE_5_PAID_NO_DELIVERY"]},
            {"metric": "Cancelled Orders Marked As Delivered", "count": counts_by_code["ISSUE_6_CANCELLED_DELIVERED"]},
            {"metric": "Total Reconciliation Issues (All 6 Checks)", "count": int(len(report_df))},
            {"metric": "Unique Orders With >= 1 Issue", "count": unique_affected_orders},
        ]
        summary_df = pd.DataFrame(summary_rows)

        # Export CSV & JSON reports
        report_csv = REPORTS_DIR / "reconciliation_report.csv"
        summary_csv = REPORTS_DIR / "reconciliation_summary.csv"
        summary_json = REPORTS_DIR / "reconciliation_summary.json"

        report_df.to_csv(report_csv, index=False)
        summary_df.to_csv(summary_csv, index=False)

        payload = {
            "generated_at": datetime.now().isoformat(timespec="seconds"),
            "database": conn.database,
            "total_orders_checked": total_orders_checked,
            "total_payments_checked": total_payments_checked,
            "total_deliveries_checked": total_deliveries_checked,
            "issue_counts": counts_by_code,
            "total_reconciliation_issues": int(len(report_df)),
            "unique_affected_orders": unique_affected_orders,
            "member3_view_cross_check": view_check_df.to_dict(orient="records"),
            "report_csv": str(report_csv.name),
            "summary_csv": str(summary_csv.name),
        }
        summary_json.write_text(json.dumps(payload, indent=2), encoding="utf-8")

        return {
            "report_df": report_df,
            "summary_df": summary_df,
            "view_check_df": view_check_df,
            "payload": payload,
        }
    finally:
        if own_conn:
            conn.close()


def main() -> int:
    try:
        result = run_reconciliation()
    except Exception as exc:
        print(f"ERROR running reconciliation engine: {exc}")
        return 1

    print("=" * 68)
    print("SHOPSPHERE ORDER RECONCILIATION ENGINE — LIVE MYSQL RESULTS")
    print("=" * 68)
    print(result["summary_df"].to_string(index=False))
    print("-" * 68)
    print("Cross-check vs Member 3 SQL View (vw_recon_summary):")
    print(result["view_check_df"].to_string(index=False))
    print("=" * 68)
    print(f"Saved: {REPORTS_DIR / 'reconciliation_report.csv'}")
    print(f"Saved: {REPORTS_DIR / 'reconciliation_summary.csv'}")
    print(f"Saved: {REPORTS_DIR / 'reconciliation_summary.json'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
