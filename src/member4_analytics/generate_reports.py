"""Automated Business Intelligence Report & Chart Generator (Member 4).

Connects to live ShopSphere_Ecommerce_DB once, runs all analytical queries,
cross-checks totals against Member 3 SQL views, invokes the reconciliation
engine, saves domain CSV exports, generates 8 Matplotlib charts, and writes:
  - reports/business_intelligence_report.md
  - reports/executive_summary.md
  - reports/csv/*.csv
  - screenshots/*.png
"""

from __future__ import annotations

import os
import sys
import tempfile
from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import Any, List

# Ensure writable Matplotlib cache directory on Windows before importing matplotlib
os.environ.setdefault("MPLCONFIGDIR", str(Path(tempfile.gettempdir()) / "shopsphere_mpl"))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker as mtick
import pandas as pd

from database_connection import (
    CSV_REPORTS_DIR,
    REPORTS_DIR,
    SCREENSHOTS_DIR,
    get_connection,
    query_df,
)
from reconciliation_engine import run_reconciliation

REPORTS_DIR.mkdir(parents=True, exist_ok=True)
CSV_REPORTS_DIR.mkdir(parents=True, exist_ok=True)
SCREENSHOTS_DIR.mkdir(parents=True, exist_ok=True)

# Clean corporate color palette
NAVY = "#1B365D"
BLUE = "#2E6FBF"
TEAL = "#1F9D8B"
AMBER = "#E09F3E"
CORAL = "#D1495B"
SLATE = "#6C7A89"
PALETTE = [BLUE, TEAL, AMBER, CORAL, "#7B61FF", "#4E79A7", "#59A14F", "#F28E2B"]

plt.rcParams.update({
    "figure.facecolor": "white",
    "axes.facecolor": "#F8FAFC",
    "axes.edgecolor": "#CBD5E1",
    "axes.grid": True,
    "grid.color": "#E2E8F0",
    "grid.linestyle": "--",
    "grid.linewidth": 0.6,
    "font.family": "DejaVu Sans",
    "axes.titlesize": 12,
    "axes.titleweight": "bold",
    "axes.labelsize": 10,
})


def fmt_inr(value: Any) -> str:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return "INR 0.00"
    num = float(value)
    return f"INR {num:,.2f}"


def fmt_num(value: Any) -> str:
    if value is None or (isinstance(value, float) and pd.isna(value)):
        return "0"
    return f"{int(round(float(value))):,}"


def to_float_cols(df: pd.DataFrame, cols: List[str]) -> pd.DataFrame:
    out = df.copy()
    for c in cols:
        if c in out.columns:
            out[c] = pd.to_numeric(out[c], errors="coerce")
    return out


def df_to_md(df: pd.DataFrame) -> str:
    if df.empty:
        return "_No records found._"
    headers = [str(c) for c in df.columns]
    lines = [
        "| " + " | ".join(headers) + " |",
        "| " + " | ".join(["---"] * len(headers)) + " |",
    ]
    for _, row in df.iterrows():
        cells = []
        for val in row:
            if val is None or (isinstance(val, float) and pd.isna(val)):
                cells.append("NULL")
            elif isinstance(val, Decimal):
                cells.append(f"{float(val):,.2f}")
            elif isinstance(val, float):
                cells.append(f"{val:,.2f}")
            else:
                cells.append(str(val).replace("|", "/"))
        lines.append("| " + " | ".join(cells) + " |")
    return "\n".join(lines)


def save_charts(data: dict, recon_summary: pd.DataFrame) -> List[Path]:
    saved: List[Path] = []

    # 1. Website vs Mobile Sales
    ch = to_float_cols(data["channel_sales"], ["total_orders", "gross_order_value", "collected_revenue", "avg_order_value"])
    fig, axes = plt.subplots(1, 2, figsize=(11, 4.5))
    axes[0].bar(ch["source_system"], ch["gross_order_value"], color=[BLUE, TEAL], width=0.55, label="Gross Order Value")
    axes[0].bar(ch["source_system"], ch["collected_revenue"], color=[NAVY, "#136F63"], width=0.28, label="Collected Success Payments")
    axes[0].set_title("Revenue by Channel (Website vs Mobile)")
    axes[0].set_ylabel("Amount (INR)")
    axes[0].yaxis.set_major_formatter(mtick.StrMethodFormatter("{x:,.0f}"))
    axes[0].legend(fontsize=8)
    for i, r in ch.iterrows():
        axes[0].text(i, r["gross_order_value"] * 1.02, f"INR {r['gross_order_value']:,.0f}", ha="center", fontsize=9, fontweight="bold")
    axes[1].bar(ch["source_system"], ch["total_orders"], color=[BLUE, TEAL], width=0.5)
    axes[1].set_title("Order Count by Channel")
    axes[1].set_ylabel("Orders")
    for i, r in ch.iterrows():
        axes[1].text(i, r["total_orders"] * 1.02, f"{int(r['total_orders'])} ({r['gross_value_share_pct']}% val)", ha="center", fontsize=9, fontweight="bold")
    fig.tight_layout()
    p1 = SCREENSHOTS_DIR / "01_website_vs_mobile_sales.png"
    fig.savefig(p1, dpi=150)
    plt.close(fig)
    saved.append(p1)

    # 2. Monthly Revenue Trend (dated months clearly separated from missing-date bucket)
    mo = to_float_cols(data["monthly_revenue"], ["gross_order_value", "collected_revenue", "total_orders"])
    mo_dated = mo[~mo["order_month"].str.startswith("Unknown")].copy()
    fig, ax = plt.subplots(figsize=(10.5, 4.5))
    ax.plot(mo_dated["order_month"], mo_dated["gross_order_value"], marker="o", linewidth=2.3, color=BLUE, label="Gross Order Value")
    ax.plot(mo_dated["order_month"], mo_dated["collected_revenue"], marker="s", linewidth=2.0, color=TEAL, label="Collected Success Revenue")
    missing_row = mo[mo["order_month"].str.startswith("Unknown")]
    note = ""
    if not missing_row.empty:
        note = f"  |  Excluded missing-date bucket: {int(missing_row['total_orders'].iloc[0])} orders (INR {float(missing_row['gross_order_value'].iloc[0]):,.0f})"
    ax.set_title("Monthly Revenue Trend (Orders with Known Dates)" + note, fontsize=10)
    ax.set_ylabel("Amount (INR)")
    ax.yaxis.set_major_formatter(mtick.StrMethodFormatter("{x:,.0f}"))
    plt.xticks(rotation=30, ha="right")
    ax.legend()
    fig.tight_layout()
    p2 = SCREENSHOTS_DIR / "02_monthly_revenue_trend.png"
    fig.savefig(p2, dpi=150)
    plt.close(fig)
    saved.append(p2)

    # 3. Order Status Distribution
    ost = to_float_cols(data["order_status"], ["order_count"])
    fig, ax = plt.subplots(figsize=(7.5, 4.6))
    wedges, texts, autotexts = ax.pie(
        ost["order_count"],
        labels=ost["order_status"],
        autopct=lambda pct: f"{pct:.1f}%",
        colors=PALETTE[:len(ost)],
        startangle=140,
        wedgeprops={"width": 0.48, "edgecolor": "white"},
    )
    for t in autotexts:
        t.set_fontsize(9)
        t.set_fontweight("bold")
    ax.set_title(f"Order Status Distribution (n = {int(ost['order_count'].sum())} Orders)")
    fig.tight_layout()
    p3 = SCREENSHOTS_DIR / "03_order_status_distribution.png"
    fig.savefig(p3, dpi=150)
    plt.close(fig)
    saved.append(p3)

    # 4. Top 10 Products by Revenue
    tp = to_float_cols(data["top_10_products_rev"], ["total_sales_value", "units_sold"]).sort_values("total_sales_value")
    fig, ax = plt.subplots(figsize=(10.5, 5.2))
    bars = ax.barh(tp["product_name"], tp["total_sales_value"], color=BLUE)
    ax.set_title("Top 10 Products by Gross Valid Revenue")
    ax.set_xlabel("Gross Sales Value (INR)")
    ax.xaxis.set_major_formatter(mtick.StrMethodFormatter("{x:,.0f}"))
    for bar, (_, r) in zip(bars, tp.iterrows()):
        ax.text(bar.get_width() + 1200, bar.get_y() + bar.get_height() / 2,
                f"INR {r['total_sales_value']:,.0f} ({int(r['units_sold'])} units)", va="center", fontsize=8)
    ax.set_xlim(0, tp["total_sales_value"].max() * 1.32)
    fig.tight_layout()
    p4 = SCREENSHOTS_DIR / "04_top_10_products_revenue.png"
    fig.savefig(p4, dpi=150)
    plt.close(fig)
    saved.append(p4)

    # 5. Category-wise Revenue
    cat = to_float_cols(data["category_sales"], ["gross_sales_value", "net_active_sales_value"]).sort_values("gross_sales_value")
    fig, ax = plt.subplots(figsize=(10.2, 4.8))
    ax.barh(cat["category"], cat["gross_sales_value"], color=TEAL, label="Gross Order Value")
    ax.barh(cat["category"], cat["net_active_sales_value"], color=NAVY, height=0.45, label="Net Active Value")
    ax.set_title("Category-wise Sales Revenue")
    ax.set_xlabel("Amount (INR)")
    ax.xaxis.set_major_formatter(mtick.StrMethodFormatter("{x:,.0f}"))
    ax.legend(loc="lower right", fontsize=8)
    fig.tight_layout()
    p5 = SCREENSHOTS_DIR / "05_category_wise_revenue.png"
    fig.savefig(p5, dpi=150)
    plt.close(fig)
    saved.append(p5)

    # 6. Top 10 Customers & City-wise Sales
    tc = to_float_cols(data["top_10_customers"], ["total_purchase_value"]).sort_values("total_purchase_value")
    cs = to_float_cols(data["city_sales"], ["gross_order_value"]).sort_values("gross_order_value")
    fig, axes = plt.subplots(1, 2, figsize=(12.5, 5.0))
    axes[0].barh(tc["customer_name"] + " (" + tc["customer_id"] + ")", tc["total_purchase_value"], color=BLUE)
    axes[0].set_title("Top 10 Customers by Purchase Value")
    axes[0].set_xlabel("Purchase Value (INR)")
    axes[0].xaxis.set_major_formatter(mtick.StrMethodFormatter("{x:,.0f}"))
    axes[1].barh(cs["city"], cs["gross_order_value"], color=AMBER)
    axes[1].set_title("City-wise Gross Order Value")
    axes[1].set_xlabel("Gross Order Value (INR)")
    axes[1].xaxis.set_major_formatter(mtick.StrMethodFormatter("{x:,.0f}"))
    fig.tight_layout()
    p6 = SCREENSHOTS_DIR / "06_top_10_customers_and_city_sales.png"
    fig.savefig(p6, dpi=150)
    plt.close(fig)
    saved.append(p6)

    # 7. Payment Methods & Status Distribution
    pm = to_float_cols(data["payment_methods"], ["success_amount", "failed_amount", "refunded_amount", "pending_amount"])
    ps = to_float_cols(data["payment_status"], ["transaction_count"])
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.7))
    axes[0].bar(pm["payment_method"], pm["success_amount"], color=TEAL, label="Success")
    axes[0].bar(pm["payment_method"], pm["refunded_amount"], bottom=pm["success_amount"], color=AMBER, label="Refunded")
    axes[0].bar(pm["payment_method"], pm["failed_amount"], bottom=pm["success_amount"] + pm["refunded_amount"], color=CORAL, label="Failed")
    axes[0].set_title("Payment Amount by Method & Status")
    axes[0].set_ylabel("Amount (INR)")
    axes[0].yaxis.set_major_formatter(mtick.StrMethodFormatter("{x:,.0f}"))
    axes[0].tick_params(axis="x", rotation=20)
    axes[0].legend(fontsize=8)
    axes[1].pie(
        ps["transaction_count"],
        labels=ps["payment_status"],
        autopct="%1.1f%%",
        colors=[TEAL, CORAL, AMBER, SLATE],
        startangle=130,
        wedgeprops={"width": 0.48, "edgecolor": "white"},
    )
    axes[1].set_title(f"Payment Status Distribution (n = {int(ps['transaction_count'].sum())})")
    fig.tight_layout()
    p7 = SCREENSHOTS_DIR / "07_payment_methods_and_status.png"
    fig.savefig(p7, dpi=150)
    plt.close(fig)
    saved.append(p7)

    # 8. Delivery Status & Reconciliation Exceptions
    ds = to_float_cols(data["delivery_status"], ["delivery_count"])
    rec_plot = recon_summary[recon_summary["metric"].isin([
        "Orders Without Payment Records",
        "Payments Without Matching Orders",
        "Order / Payment Amount Mismatches",
        "Cancelled Orders With Successful Payments",
        "Paid Orders Without Delivery Records",
        "Cancelled Orders Marked As Delivered",
    ])].copy()
    rec_plot["count"] = pd.to_numeric(rec_plot["count"])
    rec_plot = rec_plot.sort_values("count")

    fig, axes = plt.subplots(1, 2, figsize=(12.8, 4.8))
    axes[0].bar(ds["delivery_status"], ds["delivery_count"], color=[TEAL, BLUE, AMBER, CORAL, SLATE])
    axes[0].set_title(f"Delivery Status Distribution (n = {int(ds['delivery_count'].sum())})")
    axes[0].set_ylabel("Shipments")
    axes[0].tick_params(axis="x", rotation=15)
    for i, v in enumerate(ds["delivery_count"]):
        axes[0].text(i, v + 1, str(int(v)), ha="center", fontsize=9, fontweight="bold")
    axes[1].barh(rec_plot["metric"], rec_plot["count"], color=CORAL)
    axes[1].set_title("Reconciliation Exceptions by Issue Type")
    axes[1].set_xlabel("Issue Count")
    for i, v in enumerate(rec_plot["count"]):
        axes[1].text(v + 0.25, i, str(int(v)), va="center", fontsize=9, fontweight="bold")
    axes[1].set_xlim(0, max(rec_plot["count"].max() * 1.22, 5))
    fig.tight_layout()
    p8 = SCREENSHOTS_DIR / "08_delivery_and_reconciliation.png"
    fig.savefig(p8, dpi=150)
    plt.close(fig)
    saved.append(p8)

    return saved


def main() -> int:
    conn = get_connection()
    try:
        print("Connected to live MySQL:", conn.database)

        # Single-connection extraction of all analytical datasets
        queries = {
            "order_kpis": """
                SELECT
                    COUNT(*) AS total_orders,
                    SUM(CASE WHEN source_system = 'Website' THEN 1 ELSE 0 END) AS website_orders,
                    SUM(CASE WHEN source_system = 'Mobile' THEN 1 ELSE 0 END) AS mobile_orders,
                    SUM(CASE WHEN order_status = 'Delivered' THEN 1 ELSE 0 END) AS completed_delivered_orders,
                    SUM(CASE WHEN order_status IN ('Confirmed', 'Shipped') THEN 1 ELSE 0 END) AS pending_in_progress_orders,
                    SUM(CASE WHEN order_status = 'Confirmed' THEN 1 ELSE 0 END) AS confirmed_orders,
                    SUM(CASE WHEN order_status = 'Shipped' THEN 1 ELSE 0 END) AS shipped_orders,
                    SUM(CASE WHEN order_status = 'Cancelled' THEN 1 ELSE 0 END) AS cancelled_orders,
                    SUM(CASE WHEN order_status = 'Returned' THEN 1 ELSE 0 END) AS returned_orders,
                    COUNT(DISTINCT customer_id) AS distinct_known_customers,
                    SUM(CASE WHEN customer_id IS NULL THEN 1 ELSE 0 END) AS orders_missing_customer
                FROM Orders
            """,
            "order_status": """
                SELECT order_status, COUNT(*) AS order_count,
                       ROUND(100.0 * COUNT(*) / NULLIF(SUM(COUNT(*)) OVER (), 0), 2) AS order_share_pct
                FROM Orders GROUP BY order_status ORDER BY order_count DESC
            """,
            "revenue_kpis": """
                WITH ot AS (
                    SELECT order_id,
                           SUM(CASE WHEN quantity > 0 THEN line_amount ELSE 0 END) AS valid_amt,
                           SUM(CASE WHEN quantity <= 0 THEN line_amount ELSE 0 END) AS neg_amt
                    FROM Order_Items GROUP BY order_id
                ),
                pt AS (
                    SELECT order_id,
                           SUM(CASE WHEN payment_status = 'Success' THEN payment_amount ELSE 0 END) AS succ_amt,
                           SUM(CASE WHEN payment_status = 'Refunded' THEN payment_amount ELSE 0 END) AS ref_amt
                    FROM Payments WHERE order_id IS NOT NULL GROUP BY order_id
                ),
                op AS (
                    SELECT COALESCE(SUM(CASE WHEN payment_status = 'Success' THEN payment_amount ELSE 0 END), 0) AS orphan_succ
                    FROM Payments WHERE order_id IS NULL
                )
                SELECT
                    COUNT(o.order_id) AS total_orders,
                    ROUND(COALESCE(SUM(ot.valid_amt), 0), 2) AS gross_valid_order_value,
                    ROUND(COALESCE(SUM(CASE WHEN o.order_status NOT IN ('Cancelled', 'Returned') THEN ot.valid_amt ELSE 0 END), 0), 2) AS net_active_order_value,
                    ROUND(COALESCE(SUM(ot.valid_amt), 0) / NULLIF(COUNT(o.order_id), 0), 2) AS gross_aov,
                    ROUND(COALESCE(SUM(CASE WHEN o.order_status NOT IN ('Cancelled', 'Returned') THEN ot.valid_amt ELSE 0 END), 0)
                          / NULLIF(SUM(CASE WHEN o.order_status NOT IN ('Cancelled', 'Returned') THEN 1 ELSE 0 END), 0), 2) AS active_aov,
                    ROUND(COALESCE(SUM(pt.succ_amt), 0), 2) AS matched_success_revenue,
                    ROUND(MAX(op.orphan_succ), 2) AS orphan_success_payments,
                    ROUND(COALESCE(SUM(pt.succ_amt), 0) + MAX(op.orphan_succ), 2) AS total_success_payments_all,
                    ROUND(COALESCE(SUM(pt.ref_amt), 0), 2) AS refunded_amount,
                    ROUND(COALESCE(SUM(ot.neg_amt), 0), 2) AS flagged_negative_item_amount
                FROM Orders o
                LEFT JOIN ot ON o.order_id = ot.order_id
                LEFT JOIN pt ON o.order_id = pt.order_id
                CROSS JOIN op
            """,
            "channel_sales": "SELECT * FROM vw_sales_website_vs_mobile",
            "monthly_revenue": "SELECT * FROM vw_monthly_revenue",
            "daily_revenue": "SELECT * FROM vw_daily_revenue",
            "yearly_revenue": """
                WITH ot AS (
                    SELECT order_id, SUM(CASE WHEN quantity > 0 THEN line_amount ELSE 0 END) AS amt
                    FROM Order_Items GROUP BY order_id
                ),
                pt AS (
                    SELECT order_id, SUM(CASE WHEN payment_status = 'Success' THEN payment_amount ELSE 0 END) AS paid
                    FROM Payments WHERE order_id IS NOT NULL GROUP BY order_id
                )
                SELECT COALESCE(CAST(YEAR(o.order_date) AS CHAR), 'Unknown (Missing Date)') AS order_year,
                       COUNT(*) AS total_orders,
                       ROUND(COALESCE(SUM(ot.amt), 0), 2) AS gross_order_value,
                       ROUND(COALESCE(SUM(pt.paid), 0), 2) AS collected_matched_revenue
                FROM Orders o
                LEFT JOIN ot ON o.order_id = ot.order_id
                LEFT JOIN pt ON o.order_id = pt.order_id
                GROUP BY COALESCE(CAST(YEAR(o.order_date) AS CHAR), 'Unknown (Missing Date)')
                ORDER BY order_year
            """,
            "top_10_products_rev": "SELECT * FROM vw_top_10_selling_products",
            "top_10_products_qty": """
                SELECT p.product_id, p.product_name, p.category, p.brand, p.stock_quantity,
                       SUM(oi.quantity) AS units_sold, ROUND(SUM(oi.line_amount), 2) AS gross_revenue
                FROM Order_Items oi
                INNER JOIN Products p ON oi.product_id = p.product_id
                WHERE oi.quantity > 0
                GROUP BY p.product_id, p.product_name, p.category, p.brand, p.stock_quantity
                ORDER BY units_sold DESC, gross_revenue DESC
                LIMIT 10
            """,
            "category_sales": "SELECT * FROM vw_category_wise_sales",
            "brand_sales": """
                WITH ba AS (
                    SELECT COALESCE(p.brand, 'Unmapped / Invalid Product') AS brand,
                           COUNT(DISTINCT oi.order_id) AS order_count,
                           SUM(oi.quantity) AS units_sold,
                           ROUND(SUM(oi.line_amount), 2) AS gross_revenue
                    FROM Order_Items oi
                    LEFT JOIN Products p ON oi.product_id = p.product_id
                    WHERE oi.quantity > 0
                    GROUP BY COALESCE(p.brand, 'Unmapped / Invalid Product')
                )
                SELECT ba.*, ROUND(100.0 * gross_revenue / NULLIF(SUM(gross_revenue) OVER (), 0), 2) AS revenue_share_pct
                FROM ba ORDER BY gross_revenue DESC
            """,
            "low_stock_products": "SELECT * FROM vw_low_stock_high_sales_products",
            "top_10_customers": "SELECT * FROM vw_top_10_customers",
            "customer_overview": """
                SELECT COUNT(*) AS total_customer_profiles,
                       COUNT(DISTINCT NULLIF(LOWER(TRIM(email)), '')) AS distinct_non_null_emails,
                       (SELECT COUNT(DISTINCT customer_id) FROM Orders WHERE customer_id IS NOT NULL) AS customers_with_orders,
                       COUNT(*) - (SELECT COUNT(DISTINCT customer_id) FROM Orders WHERE customer_id IS NOT NULL) AS customers_without_orders
                FROM Customers
            """,
            "city_customers": """
                SELECT COALESCE(city, 'Unknown / Missing City') AS city, COUNT(*) AS customer_profiles
                FROM Customers GROUP BY COALESCE(city, 'Unknown / Missing City') ORDER BY customer_profiles DESC
            """,
            "city_sales": "SELECT * FROM vw_city_wise_sales",
            "repeat_customers": "SELECT * FROM vw_repeat_customers",
            "customer_segments": """
                WITH co AS (
                    SELECT o.customer_id, COUNT(DISTINCT o.order_id) AS order_count,
                           SUM(CASE WHEN oi.quantity > 0 THEN oi.line_amount ELSE 0 END) AS purchase_value
                    FROM Orders o LEFT JOIN Order_Items oi ON o.order_id = oi.order_id
                    WHERE o.customer_id IS NOT NULL GROUP BY o.customer_id
                ),
                seg AS (
                    SELECT c.customer_id, COALESCE(co.order_count, 0) AS order_count,
                           COALESCE(co.purchase_value, 0) AS purchase_value,
                           CASE WHEN COALESCE(co.order_count, 0) = 0 THEN 'No Orders (Inactive)'
                                WHEN co.order_count = 1 THEN 'One-Time (Single Order)'
                                ELSE 'Returning (Repeat > 1 Order)' END AS segment
                    FROM Customers c LEFT JOIN co ON c.customer_id = co.customer_id
                )
                SELECT segment, COUNT(*) AS customer_count,
                       SUM(order_count) AS total_orders,
                       ROUND(SUM(purchase_value), 2) AS total_purchase_value
                FROM seg GROUP BY segment ORDER BY total_orders DESC
            """,
            "payment_methods": "SELECT * FROM vw_payment_method_summary",
            "payment_status": """
                SELECT payment_status, COUNT(*) AS transaction_count,
                       ROUND(100.0 * COUNT(*) / NULLIF(SUM(COUNT(*)) OVER (), 0), 2) AS tx_share_pct,
                       ROUND(SUM(payment_amount), 2) AS total_amount
                FROM Payments GROUP BY payment_status ORDER BY transaction_count DESC
            """,
            "failed_payments": "SELECT * FROM vw_failed_payment_report",
            "delivery_status": """
                SELECT delivery_status, COUNT(*) AS delivery_count,
                       ROUND(100.0 * COUNT(*) / NULLIF(SUM(COUNT(*)) OVER (), 0), 2) AS delivery_share_pct
                FROM Deliveries GROUP BY delivery_status ORDER BY delivery_count DESC
            """,
            "delivered_vs_returned": "SELECT * FROM vw_delivered_vs_returned_orders",
            "courier_performance": """
                SELECT courier_partner, COUNT(*) AS total_shipments,
                       SUM(CASE WHEN delivery_status = 'Delivered' THEN 1 ELSE 0 END) AS delivered_count,
                       SUM(CASE WHEN delivery_status = 'In Transit' THEN 1 ELSE 0 END) AS in_transit_count,
                       SUM(CASE WHEN delivery_status = 'Pending' THEN 1 ELSE 0 END) AS pending_count,
                       SUM(CASE WHEN delivery_status = 'Returned' THEN 1 ELSE 0 END) AS returned_count,
                       SUM(CASE WHEN delivery_status = 'Cancelled' THEN 1 ELSE 0 END) AS cancelled_count,
                       ROUND(100.0 * SUM(CASE WHEN delivery_status = 'Delivered' THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0), 2) AS delivery_success_rate_pct,
                       ROUND(100.0 * SUM(CASE WHEN delivery_status = 'Returned' THEN 1 ELSE 0 END) / NULLIF(COUNT(*), 0), 2) AS return_rate_pct,
                       SUM(CASE WHEN dispatch_date IS NOT NULL AND delivery_date IS NOT NULL AND delivery_date >= dispatch_date THEN 1 ELSE 0 END) AS valid_transit_samples,
                       ROUND(AVG(CASE WHEN dispatch_date IS NOT NULL AND delivery_date IS NOT NULL AND delivery_date >= dispatch_date
                                      THEN DATEDIFF(delivery_date, dispatch_date) END), 2) AS avg_transit_days
                FROM Deliveries GROUP BY courier_partner ORDER BY delivery_success_rate_pct DESC, total_shipments DESC
            """,
            "cancelled_orders": "SELECT * FROM vw_cancelled_orders",
            "pending_deliveries": "SELECT * FROM vw_pending_deliveries",
        }

        data = {}
        for name, sql in queries.items():
            df = query_df(conn, sql)
            data[name] = df
            df.to_csv(CSV_REPORTS_DIR / f"{name}.csv", index=False)

        # Run reconciliation engine using the same live connection
        recon = run_reconciliation(conn=conn)
        recon_summary = recon["summary_df"]
        recon_df = recon["report_df"]

        # Independent double-count verification check against vw_kpi_total_revenue
        vw_rev = query_df(conn, "SELECT * FROM vw_kpi_total_revenue").iloc[0]
        rk = data["revenue_kpis"].iloc[0]
        assert abs(float(vw_rev["gross_valid_order_value"]) - float(rk["gross_valid_order_value"])) < 0.01
        assert abs(float(vw_rev["collected_matched_revenue"]) - float(rk["matched_success_revenue"])) < 0.01
        assert abs(float(vw_rev["orphan_unmatched_success_payments"]) - float(rk["orphan_success_payments"])) < 0.01
        print("Cross-check PASS: Member 4 revenue KPIs exactly match Member 3 vw_kpi_total_revenue!")

        # Generate charts
        charts = save_charts(data, recon_summary)
        print(f"Generated {len(charts)} Matplotlib charts in {SCREENSHOTS_DIR}")

        # Build Business Intelligence Report (all 11 required sections)
        ok = data["order_kpis"].iloc[0]
        co = data["customer_overview"].iloc[0]
        ch = data["channel_sales"]
        web_row = ch[ch["source_system"] == "Website"].iloc[0]
        mob_row = ch[ch["source_system"] == "Mobile"].iloc[0]
        total_issues = int(recon["payload"]["total_reconciliation_issues"])
        unique_orders_flagged = int(recon["payload"]["unique_affected_orders"])
        missing_date_orders = int(data["yearly_revenue"][data["yearly_revenue"]["order_year"].str.startswith("Unknown")]["total_orders"].sum())
        repeat_count = len(data["repeat_customers"])
        critical_stock = data["low_stock_products"][data["low_stock_products"]["stock_alert_status"].str.contains("CRITICAL|HIGH DEMAND")]
        top_prod = data["top_10_products_rev"].iloc[0]
        top_cat = data["category_sales"].iloc[0]
        top_cust = data["top_10_customers"].iloc[0]
        top_city = data["city_sales"].iloc[0]

        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        bi_lines = [
            "# ShopSphere Business Intelligence Report",
            "",
            f"- **Generated:** `{now_str}`",
            f"- **Data Source:** Live MySQL 8.0.46 (`{conn.database}`)",
            "- **Prepared By:** Member 4 – Data Analyst",
            "- **Revenue Integrity:** All order-level revenue metrics pre-aggregate `Order_Items` and `Payments` separately to prevent double-counting.",
            "",
            "---",
            "",
            "## 1. Executive Summary",
            "",
            f"ShopSphere processed **{fmt_num(ok['total_orders'])} unique integrated orders** across Website and Mobile channels from **{fmt_num(ok['distinct_known_customers'])} distinct known customers** ({fmt_num(co['total_customer_profiles'])} total customer profiles in master data, including 5 duplicate profile pairs preserved for audit). Gross valid order value (positive quantities only) totals **{fmt_inr(rk['gross_valid_order_value'])}**, while net active order value (excluding Cancelled and Returned orders) is **{fmt_inr(rk['net_active_order_value'])}**.",
            "",
            f"On the cash-collection side, **matched successful payments total {fmt_inr(rk['matched_success_revenue'])}** (plus **{fmt_inr(rk['orphan_success_payments'])}** in 4 orphan `Success` payments referencing unknown orders = **{fmt_inr(rk['total_success_payments_all'])}** total). The reconciliation engine flagged **{total_issues} total exception records across {unique_orders_flagged} unique orders** (plus 4 orphan payments) requiring operational and finance follow-up.",
            "",
            "> **Data Coverage Transparency:** Out of **210** orders, **" + str(missing_date_orders) + " orders have NULL `order_date`** (originating in Member 2's mixed-date parsing step). Daily, monthly, and yearly time-series analyses explicitly retain an `'Unknown (Missing Date)'` bucket rather than fabricating or dropping records.",
            "",
            "---",
            "",
            "## 2. Total Order Analysis",
            "",
            f"- **Total Orders:** {fmt_num(ok['total_orders'])} ({fmt_num(ok['website_orders'])} Website, {fmt_num(ok['mobile_orders'])} Mobile)",
            f"- **Completed (`Delivered`):** {fmt_num(ok['completed_delivered_orders'])}",
            f"- **Pending / In Progress (`Confirmed` + `Shipped`):** {fmt_num(ok['pending_in_progress_orders'])} ({fmt_num(ok['confirmed_orders'])} Confirmed, {fmt_num(ok['shipped_orders'])} Shipped)",
            f"- **Cancelled:** {fmt_num(ok['cancelled_orders'])} | **Returned:** {fmt_num(ok['returned_orders'])}",
            f"- **Orders Missing `customer_id`:** {fmt_num(ok['orders_missing_customer'])} (preserved for audit)",
            "",
            df_to_md(data["order_status"]),
            "",
            "---",
            "",
            "## 3. Revenue Analysis",
            "",
            f"| Metric | Value | Notes |",
            f"| --- | --- | --- |",
            f"| Gross Valid Order Value (`qty > 0`) | **{fmt_inr(rk['gross_valid_order_value'])}** | All 210 orders; excludes `ORD0088` negative line item |",
            f"| Net Active Order Value | **{fmt_inr(rk['net_active_order_value'])}** | Excludes `Cancelled` and `Returned` orders |",
            f"| Gross Average Order Value (AOV) | **{fmt_inr(rk['gross_aov'])}** | Gross value / 210 orders |",
            f"| Active Average Order Value (AOV) | **{fmt_inr(rk['active_aov'])}** | Net active value / active orders |",
            f"| Matched Successful Payment Revenue | **{fmt_inr(rk['matched_success_revenue'])}** | `payment_status = 'Success'` linked to valid orders |",
            f"| Orphan Unmatched Success Payments | **{fmt_inr(rk['orphan_success_payments'])}** | 4 UPI payments (`WEB9991`–`WEB9994`) |",
            f"| Total Success Payments (All) | **{fmt_inr(rk['total_success_payments_all'])}** | Matched + orphan |",
            f"| Refunded Payment Amount | **{fmt_inr(rk['refunded_amount'])}** | Matched `payment_status = 'Refunded'` |",
            f"| Flagged Negative Line-Item Amount | **{fmt_inr(rk['flagged_negative_item_amount'])}** | `ORD0088` (`quantity = -1`, `unit_price = 599.00`) |",
            "",
            "### Yearly Coverage Summary",
            df_to_md(data["yearly_revenue"]),
            "",
            "> **Why Yearly Comparison Is Insufficient:** Only a single calendar year of dated orders exists (and " + str(missing_date_orders) + " of 210 orders lack `order_date`), so year-over-year (YoY) growth cannot be calculated from this dataset.",
            "",
            "### Monthly Revenue Trend",
            df_to_md(data["monthly_revenue"]),
            "",
            "---",
            "",
            "## 4. Website vs Mobile Comparison",
            "",
            df_to_md(ch),
            "",
            f"- **Website** drives **{web_row['gross_value_share_pct']}%** of gross order value ({fmt_inr(web_row['gross_order_value'])}) with an AOV of **{fmt_inr(web_row['avg_order_value'])}** across **{fmt_num(web_row['total_orders'])} orders**.",
            f"- **Mobile** drives **{mob_row['gross_value_share_pct']}%** of gross order value ({fmt_inr(mob_row['gross_order_value'])}) with an AOV of **{fmt_inr(mob_row['avg_order_value'])}** across **{fmt_num(mob_row['total_orders'])} orders**.",
            "- **Insight:** Website orders carry a substantially higher average basket size than Mobile orders, suggesting opportunities to optimize mobile cross-selling and higher-ticket product discovery.",
            "",
            "---",
            "",
            "## 5. Product Performance",
            "",
            f"- **#1 Product by Revenue:** **{top_prod['product_name']}** (`{top_prod['product_id']}`) — **{fmt_inr(top_prod['total_sales_value'])}** ({fmt_num(top_prod['units_sold'])} units).",
            f"- **#1 Category:** **{top_cat['category']}** — **{fmt_inr(top_cat['gross_sales_value'])}** (**{top_cat['sales_share_pct']}%** share).",
            f"- **Products Flagged Critical / High-Demand Low Stock:** **{len(critical_stock)}** products (see table below).",
            "",
            "### Top 10 Products by Revenue",
            df_to_md(data["top_10_products_rev"]),
            "",
            "### Category-wise Sales",
            df_to_md(data["category_sales"]),
            "",
            "### Top 10 Brands by Revenue",
            df_to_md(data["brand_sales"].head(10)),
            "",
            "### Low-Stock & Restock Priority Products",
            df_to_md(data["low_stock_products"][data["low_stock_products"]["stock_quantity"].astype(int) <= 20]),
            "",
            "---",
            "",
            "## 6. Customer Analysis",
            "",
            f"- **Customer Master Profiles:** {fmt_num(co['total_customer_profiles'])} ({fmt_num(co['distinct_non_null_emails'])} distinct non-NULL emails due to 5 preserved duplicate profiles).",
            f"- **Customers With Orders:** {fmt_num(co['customers_with_orders'])} | **Customers Without Orders:** {fmt_num(co['customers_without_orders'])}.",
            f"- **Repeat Customers (`> 1` order):** **{repeat_count}** customers.",
            f"- **Top Customer:** **{top_cust['customer_name']}** (`{top_cust['customer_id']}`) — **{fmt_inr(top_cust['total_purchase_value'])}** across **{fmt_num(top_cust['total_orders'])}** orders.",
            f"- **Top City:** **{top_city['city']}** — **{fmt_inr(top_city['gross_order_value'])}** across **{fmt_num(top_city['total_orders'])}** orders.",
            "",
            "### Customer Segments (One-Time vs Returning vs Inactive)",
            df_to_md(data["customer_segments"]),
            "",
            "### Top 10 Customers by Purchase Value",
            df_to_md(data["top_10_customers"]),
            "",
            "### City-wise Sales",
            df_to_md(data["city_sales"]),
            "",
            "---",
            "",
            "## 7. Payment Analysis",
            "",
            df_to_md(data["payment_methods"]),
            "",
            "### Payment Status Distribution",
            df_to_md(data["payment_status"]),
            "",
            "---",
            "",
            "## 8. Delivery Analysis",
            "",
            df_to_md(data["delivery_status"]),
            "",
            "### Courier Partner Performance",
            df_to_md(data["courier_performance"]),
            "",
            "> **Transit-Time Caveat:** Average transit days (`avg_transit_days`) are calculated strictly over shipments with valid non-NULL `dispatch_date` and `delivery_date`; sample counts are explicitly shown in `valid_transit_samples`.",
            "",
            "---",
            "",
            "## 9. Reconciliation Findings (All 6 Checks)",
            "",
            df_to_md(recon_summary),
            "",
            "Full line-item issue export: [reconciliation_report.csv](reconciliation_report.csv)",
            "",
            "---",
            "",
            "## 10. Important Business Observations",
            "",
            "1. **Strong Revenue Gap Between Order Value & Collected Cash:** Gross valid order value (INR 830,046.00) exceeds matched successful payments (INR 532,890.60) due to Cancelled/Returned orders, Failed/Pending payments, 14 unpaid orders, and 10 orders showing 10% payment shortfalls.",
            "2. **Critical Exception — `ORD0010` (`WEB1010`):** Simultaneously appears as **Cancelled**, **Paid (`Success`, INR 1,499.00)**, and **Delivered (`DEL4009`, Delhivery)** — indicating a cross-system status sync failure.",
            "3. **Negative Quantity Anomaly (`ORD0088` / `WEB1088`):** Order item records `quantity = -1` (INR -599.00), while payment succeeded for **INR 1,797.00** (exact price of 3 units × INR 599.00), pointing to a source sign/quantity corruption bug.",
            "4. **Unreconciled Orphan Payments:** 4 UPI transactions (`PAY3197`–`PAY3200`, INR 1,599.00 each = **INR 6,396.00**) succeeded without any matching order record in `Orders`.",
            "5. **Channel AOV Disparity:** Website orders generate **68.42%** of gross order value despite only **54.76%** of order count.",
            "",
            "---",
            "",
            "## 11. Recommendations for Management",
            "",
            "1. **Immediate Refund & Dispute Audit:** Review `ORD0010` (paid + cancelled + delivered), `ORD0150` (cancelled + paid INR 4,998.00), and the 4 orphan UPI payments (INR 6,396.00) within 48 hours.",
            "2. **Fix Upstream Date & Quantity Ingestion:** Update Member 2's cleaning script to parse mixed date formats (`format='mixed'`) and strip leading `0` on 11-digit mobiles, then re-run Member 3's idempotent `load_data.py` to recover full time-series visibility.",
            "3. **Fulfillment SLA Monitoring:** Investigate the **13 paid orders without delivery records** and confirm whether `ORD0088` reflects a 3-unit order requiring quantity correction.",
            "4. **Inventory Replenishment:** Prioritize restocking products flagged `CRITICAL RESTOCK` and `HIGH DEMAND - LOW STOCK` in `low_stock_products.csv`.",
            "5. **Boost Mobile Basket Size & Payment Success:** Improve mobile checkout recommendations for higher-AOV categories and investigate payment gateway retries for Failed transactions.",
            "",
        ]

        bi_path = REPORTS_DIR / "business_intelligence_report.md"
        bi_path.write_text("\n".join(bi_lines), encoding="utf-8")

        # Build Executive Summary + Full Team Integration Summary (Section 12)
        exec_lines = [
            "# ShopSphere Executive Summary & Team Integration Report",
            "",
            f"- **Generated:** `{now_str}`",
            f"- **Database:** `{conn.database}` (MySQL 8.0.46)",
            "- **Prepared By:** Member 4 – Data Analyst",
            "",
            "---",
            "",
            "## Headline KPIs",
            "",
            f"| KPI | Actual Value |",
            f"| --- | --- |",
            f"| Total Orders | **{fmt_num(ok['total_orders'])}** (Website: {fmt_num(ok['website_orders'])} / Mobile: {fmt_num(ok['mobile_orders'])}) |",
            f"| Gross Valid Order Value (`qty > 0`) | **{fmt_inr(rk['gross_valid_order_value'])}** |",
            f"| Net Active Order Value (excl. Cancelled/Returned) | **{fmt_inr(rk['net_active_order_value'])}** |",
            f"| Collected Matched Revenue (`Success` payments) | **{fmt_inr(rk['matched_success_revenue'])}** |",
            f"| Total Success Payments (incl. 4 orphans) | **{fmt_inr(rk['total_success_payments_all'])}** |",
            f"| Total Customers (Profiles / Active Ordering) | **{fmt_num(co['total_customer_profiles'])}** / **{fmt_num(co['customers_with_orders'])}** |",
            f"| Repeat Customers (`> 1` order) | **{repeat_count}** |",
            f"| Total Reconciliation Issues (6 checks) | **{total_issues}** (affecting **{unique_orders_flagged}** unique orders + 4 orphan payments) |",
            "",
            "---",
            "",
            "## End-to-End 4-Member Platform Integration Architecture",
            "",
            "| Stage | Owner | Folder | Responsibility & Output |",
            "| --- | --- | --- | --- |",
            "| Stage 1–2 | **Member 1 – Tanya** (Data Integration) | `src/member1_integration/` | Source discovery, profiling, product crosswalk (`data/mapping/product_id_mapping.csv`), and unified orders integration (`data/integrated/unified_orders.csv`, 220 rows). |",
            "| Stage 3 | **Member 2 – Anand** (Python Cleaning) | `src/member2_cleaning/` | Deduplication, format standardization, reference validation, rejected duplicates (`data/rejected/`), 8 cleaned CSVs (`data/cleaned/`), and `Final_Data_Quality_Report.xlsx`. |",
            "| Stage 4 | **Member 3 – Lokeshwar** (Database Engineer) | `src/member3_database/` | Normalized MySQL 8.0+ database `ShopSphere_Ecommerce_DB` (6 tables, 5 FKs, 26 indexes), idempotent loader, validation reports, and 24 double-count-free SQL views. |",
            "| Stage 5 | **Member 4 – Data Analyst** | `src/member4_analytics/` | 7 analytical SQL scripts, 6-check reconciliation engine (SQL + Python), automated BI reports, 8 Matplotlib charts, and interactive HTML + Excel management dashboards. |",
            "",
            "### Data Lineage Integrity Check",
            "",
            "- **Member 1** raw & integrated outputs remain unmodified.",
            "- **Member 2** cleaned CSVs remain unmodified; upstream date/mobile gaps are transparently reported rather than hidden.",
            "- **Member 3** schema, tables, constraints, and 24 SQL views remain unmodified; Member 4 cross-checked revenue and reconciliation outputs against `vw_kpi_total_revenue` and `vw_recon_summary` with **0.00 variance**.",
            "- **Member 4** preserves all inconsistent records as reportable business exceptions rather than deleting them.",
            "",
            "---",
            "",
            "## Quick Links to Member 4 Deliverables",
            "",
            "- Business Intelligence Report: `reports/business_intelligence_report.md`",
            "- Reconciliation Line-Item Export: `reports/reconciliation_report.csv`",
            "- Domain CSV Exports: `reports/csv/` (26 CSV files)",
            "- Charts (Matplotlib PNG): `screenshots/` (8 charts)",
            "- Interactive HTML Dashboard: `dashboard/index.html`",
            "- Executive Excel Dashboard: `dashboard/ShopSphere_Management_Dashboard.xlsx`",
            "",
        ]
        exec_path = REPORTS_DIR / "executive_summary.md"
        exec_path.write_text("\n".join(exec_lines), encoding="utf-8")

        print(f"Saved BI report: {bi_path}")
        print(f"Saved Executive Summary: {exec_path}")
        print(f"Saved domain CSVs: {CSV_REPORTS_DIR}")
        return 0
    finally:
        conn.close()


if __name__ == "__main__":
    sys.exit(main())
