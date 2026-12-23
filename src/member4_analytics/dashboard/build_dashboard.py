"""ShopSphere Management Dashboard Builder (Member 4 – Data Analyst).

Note on BI Tooling:
  Power BI Desktop is NOT installed in this Windows environment. Per task
  requirements, this script builds TWO genuine, interactive, live-MySQL-driven
  management dashboard deliverables (NOT static screenshots):

  1. dashboard/index.html
     Self-contained, offline-capable interactive HTML Management Dashboard with:
       - 5 working filters (Date Range, Source System, City, Product Category,
         Order Status) + Reset button
       - 6 dynamic Executive KPI Cards
       - Interactive tabs (Sales, Products, Customers, Payments & Delivery,
         Reconciliation, Order Explorer)
       - Dynamic Canvas/SVG charts rendered straight from live MySQL records
  2. dashboard/ShopSphere_Management_Dashboard.xlsx
     Executive Excel Management Dashboard (via xlsxwriter) with KPI summary
     cards, 6 native Excel charts, formatted tables, conditional severity
     colors, and Excel AutoFilters on Order_Data and Reconciliation tabs.

Refresh anytime from live MySQL:
    python src/member4_analytics/dashboard/build_dashboard.py
"""

from __future__ import annotations

import json
import sys
from datetime import datetime
from pathlib import Path

import pandas as pd
import xlsxwriter

SCRIPT_DIR = Path(__file__).resolve().parent
MEMBER4_DIR = SCRIPT_DIR.parent
sys.path.insert(0, str(MEMBER4_DIR))

from database_connection import DASHBOARD_DIR, get_connection, query_df
from reconciliation_engine import run_reconciliation

DASHBOARD_DIR.mkdir(parents=True, exist_ok=True)


def extract_live_data(conn) -> dict:
    """Single-pass extraction of flat fact tables + reference tables from MySQL."""
    orders_fact = query_df(
        conn,
        """
        WITH ot AS (
            SELECT
                order_id,
                SUM(CASE WHEN quantity > 0 THEN quantity ELSE 0 END) AS units_sold,
                SUM(CASE WHEN quantity > 0 THEN line_amount ELSE 0 END) AS valid_order_value,
                MIN(product_id) AS product_id,
                MIN(source_product_code) AS source_product_code,
                SUM(CASE WHEN quantity <= 0 THEN line_amount ELSE 0 END) AS negative_line_amount
            FROM Order_Items
            GROUP BY order_id
        ),
        pt AS (
            SELECT
                order_id,
                SUM(CASE WHEN payment_status = 'Success' THEN payment_amount ELSE 0 END) AS paid_amount,
                SUM(CASE WHEN payment_status = 'Refunded' THEN payment_amount ELSE 0 END) AS refunded_amount,
                GROUP_CONCAT(DISTINCT payment_method ORDER BY payment_method SEPARATOR ', ') AS payment_methods,
                GROUP_CONCAT(DISTINCT payment_status ORDER BY payment_status SEPARATOR ', ') AS payment_statuses
            FROM Payments
            WHERE order_id IS NOT NULL
            GROUP BY order_id
        ),
        dl AS (
            SELECT
                order_id,
                GROUP_CONCAT(DISTINCT delivery_status ORDER BY delivery_status SEPARATOR ', ') AS delivery_statuses,
                GROUP_CONCAT(DISTINCT courier_partner ORDER BY courier_partner SEPARATOR ', ') AS courier_partners
            FROM Deliveries
            WHERE order_id IS NOT NULL
            GROUP BY order_id
        )
        SELECT
            o.order_id,
            o.source_order_id,
            o.source_system,
            o.order_date,
            o.order_status,
            o.customer_id,
            COALESCE(c.customer_name, 'Unknown / Missing') AS customer_name,
            COALESCE(c.city, 'Unknown / Missing City') AS city,
            ot.product_id,
            COALESCE(p.product_name, CONCAT('Unmapped (', ot.source_product_code, ')')) AS product_name,
            COALESCE(p.category, 'Unmapped / Invalid Product') AS category,
            COALESCE(p.brand, 'Unmapped') AS brand,
            COALESCE(ot.units_sold, 0) AS units_sold,
            ROUND(COALESCE(ot.valid_order_value, 0.00), 2) AS valid_order_value,
            ROUND(COALESCE(ot.negative_line_amount, 0.00), 2) AS negative_line_amount,
            ROUND(COALESCE(pt.paid_amount, 0.00), 2) AS paid_amount,
            ROUND(COALESCE(pt.refunded_amount, 0.00), 2) AS refunded_amount,
            COALESCE(pt.payment_methods, 'None') AS payment_methods,
            COALESCE(pt.payment_statuses, 'No Payment') AS payment_statuses,
            COALESCE(dl.delivery_statuses, 'No Delivery') AS delivery_statuses,
            COALESCE(dl.courier_partners, 'Unassigned') AS courier_partners
        FROM Orders o
        LEFT JOIN Customers c ON o.customer_id = c.customer_id
        LEFT JOIN ot ON o.order_id = ot.order_id
        LEFT JOIN Products p ON ot.product_id = p.product_id
        LEFT JOIN pt ON o.order_id = pt.order_id
        LEFT JOIN dl ON o.order_id = dl.order_id
        ORDER BY o.order_id
        """,
    )

    products = query_df(
        conn,
        """
        SELECT p.product_id, p.product_name, p.category, p.brand,
               p.unit_price, p.stock_quantity,
               COALESCE(SUM(CASE WHEN oi.quantity > 0 THEN oi.quantity ELSE 0 END), 0) AS units_sold,
               ROUND(COALESCE(SUM(CASE WHEN oi.quantity > 0 THEN oi.line_amount ELSE 0 END), 0.00), 2) AS gross_revenue
        FROM Products p
        LEFT JOIN Order_Items oi ON p.product_id = oi.product_id
        GROUP BY p.product_id, p.product_name, p.category, p.brand, p.unit_price, p.stock_quantity
        ORDER BY gross_revenue DESC
        """,
    )
    customers = query_df(conn, "SELECT customer_id, customer_name, city FROM Customers ORDER BY customer_id")
    payments = query_df(
        conn,
        """
        SELECT payment_id, order_id, order_reference, payment_date,
               payment_method, payment_amount, payment_status
        FROM Payments ORDER BY payment_id
        """,
    )
    deliveries = query_df(
        conn,
        """
        SELECT delivery_id, order_id, order_reference, courier_partner,
               dispatch_date, delivery_date, delivery_status
        FROM Deliveries ORDER BY delivery_id
        """,
    )
    recon = run_reconciliation(conn=conn)

    # Convert date/Decimal safely for JSON serialization
    for df in (orders_fact, payments, deliveries):
        for col in df.columns:
            if "date" in col:
                df[col] = df[col].apply(lambda v: v.strftime("%Y-%m-%d") if pd.notna(v) and hasattr(v, "strftime") else (str(v) if pd.notna(v) else None))

    def normalize(df: pd.DataFrame) -> list:
        records = df.to_dict(orient="records")
        cleaned = []
        for rec in records:
            out = {}
            for k, v in rec.items():
                if v is None or (isinstance(v, float) and pd.isna(v)):
                    out[k] = None
                elif hasattr(v, "isoformat") and not isinstance(v, str):
                    out[k] = v.isoformat()
                elif type(v).__name__ in ("Decimal", "float64", "float32"):
                    out[k] = float(v)
                elif type(v).__name__ in ("int64", "int32"):
                    out[k] = int(v)
                else:
                    out[k] = v
            cleaned.append(out)
        return cleaned

    return {
        "orders_fact_df": orders_fact,
        "products_df": products,
        "customers_df": customers,
        "payments_df": payments,
        "deliveries_df": deliveries,
        "recon_df": recon["report_df"],
        "recon_summary_df": recon["summary_df"],
        "json_payload": {
            "meta": {
                "database": conn.database,
                "generated_at": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "total_customers_master": int(len(customers)),
                "total_products_master": int(len(products)),
                "orphan_payments_count": int(payments["order_id"].isna().sum()),
                "orphan_success_amount": round(float(
                    pd.to_numeric(payments.loc[payments["order_id"].isna() & (payments["payment_status"] == "Success"), "payment_amount"]).sum()
                ), 2),
            },
            "orders": normalize(orders_fact),
            "products": normalize(products),
            "payments": normalize(payments),
            "deliveries": normalize(deliveries),
            "reconciliation": normalize(recon["report_df"]),
            "recon_summary": normalize(recon["summary_df"]),
        },
    }


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width, initial-scale=1.0" />
<title>ShopSphere Management Dashboard</title>
<style>
  :root {
    --bg: #0f172a;
    --panel: #1e293b;
    --panel-alt: #263449;
    --border: #334155;
    --text: #f1f5f9;
    --muted: #94a3b8;
    --blue: #3b82f6;
    --teal: #14b8a6;
    --amber: #f59e0b;
    --coral: #f43f5e;
    --purple: #8b5cf6;
  }
  * { box-sizing: border-box; }
  body {
    margin: 0; font-family: "Segoe UI", system-ui, -apple-system, sans-serif;
    background: var(--bg); color: var(--text); font-size: 13px;
  }
  header {
    background: linear-gradient(135deg, #1b365d 0%, #0f172a 100%);
    padding: 16px 24px; border-bottom: 1px solid var(--border);
    display: flex; flex-wrap: wrap; justify-content: space-between; align-items: center; gap: 12px;
  }
  header h1 { margin: 0; font-size: 20px; letter-spacing: 0.3px; }
  header .sub { color: var(--muted); font-size: 12px; margin-top: 3px; }
  .badge {
    background: rgba(20,184,166,0.18); color: #5eead4; border: 1px solid rgba(20,184,166,0.4);
    padding: 4px 10px; border-radius: 999px; font-size: 11px; font-weight: 600;
  }
  .container { max-width: 1460px; margin: 0 auto; padding: 18px 22px 40px; }
  .filters {
    display: grid; grid-template-columns: repeat(auto-fit, minmax(160px, 1fr));
    gap: 10px; background: var(--panel); border: 1px solid var(--border);
    border-radius: 10px; padding: 12px 14px; margin-bottom: 16px; align-items: end;
  }
  .filters label { display: block; font-size: 11px; color: var(--muted); margin-bottom: 4px; font-weight: 600; text-transform: uppercase; }
  .filters select, .filters input[type="date"], .filters button {
    width: 100%; padding: 7px 9px; border-radius: 6px; border: 1px solid var(--border);
    background: var(--bg); color: var(--text); font-size: 12px;
  }
  .filters button {
    background: var(--blue); border-color: var(--blue); cursor: pointer; font-weight: 600;
  }
  .filters button:hover { filter: brightness(1.1); }
  .chk-wrap { display: flex; align-items: center; gap: 6px; color: var(--muted); font-size: 11px; padding-top: 16px; }
  .kpis {
    display: grid; grid-template-columns: repeat(auto-fit, minmax(195px, 1fr));
    gap: 12px; margin-bottom: 16px;
  }
  .kpi {
    background: var(--panel); border: 1px solid var(--border); border-radius: 10px;
    padding: 14px 16px; border-top: 3px solid var(--blue);
  }
  .kpi.teal { border-top-color: var(--teal); }
  .kpi.amber { border-top-color: var(--amber); }
  .kpi.coral { border-top-color: var(--coral); }
  .kpi.purple { border-top-color: var(--purple); }
  .kpi .lbl { color: var(--muted); font-size: 11px; text-transform: uppercase; font-weight: 600; }
  .kpi .val { font-size: 24px; font-weight: 700; margin: 6px 0 2px; }
  .kpi .hint { color: var(--muted); font-size: 11px; }
  .tabs { display: flex; flex-wrap: wrap; gap: 6px; margin-bottom: 14px; }
  .tab {
    padding: 8px 14px; border-radius: 8px; border: 1px solid var(--border);
    background: var(--panel); color: var(--muted); cursor: pointer; font-weight: 600; font-size: 12px;
  }
  .tab.active { background: var(--blue); color: #fff; border-color: var(--blue); }
  .section { display: none; }
  .section.active { display: block; }
  .grid-2 { display: grid; grid-template-columns: repeat(auto-fit, minmax(420px, 1fr)); gap: 14px; margin-bottom: 14px; }
  .card {
    background: var(--panel); border: 1px solid var(--border); border-radius: 10px; padding: 14px 16px;
  }
  .card h3 { margin: 0 0 10px; font-size: 14px; color: #e2e8f0; }
  .bar-row { display: grid; grid-template-columns: 165px 1fr 110px; gap: 8px; align-items: center; margin: 7px 0; }
  .bar-row .name { white-space: nowrap; overflow: hidden; text-overflow: ellipsis; color: #cbd5e1; font-size: 12px; }
  .bar-track { background: #0f172a; border-radius: 6px; height: 18px; overflow: hidden; border: 1px solid #293548; }
  .bar-fill { height: 100%; border-radius: 5px; transition: width 0.25s ease; }
  .bar-val { text-align: right; font-variant-numeric: tabular-nums; font-weight: 600; font-size: 12px; }
  table { width: 100%; border-collapse: collapse; font-size: 12px; }
  th, td { padding: 7px 9px; border-bottom: 1px solid var(--border); text-align: left; }
  th { color: var(--muted); font-size: 11px; text-transform: uppercase; background: var(--panel-alt); position: sticky; top: 0; }
  tr:hover td { background: rgba(59,130,246,0.08); }
  .tbl-wrap { max-height: 410px; overflow: auto; border: 1px solid var(--border); border-radius: 8px; }
  .sev { padding: 2px 7px; border-radius: 999px; font-size: 10px; font-weight: 700; display: inline-block; }
  .sev.CRITICAL { background: rgba(244,63,94,0.22); color: #fda4af; }
  .sev.HIGH { background: rgba(245,158,11,0.22); color: #fcd34d; }
  .sev.MEDIUM { background: rgba(59,130,246,0.22); color: #93c5fd; }
  .legend { display: flex; flex-wrap: wrap; gap: 10px; margin-top: 8px; font-size: 11px; color: var(--muted); }
  .dot { display: inline-block; width: 10px; height: 10px; border-radius: 3px; margin-right: 4px; vertical-align: middle; }
  .donut-wrap { display: flex; flex-wrap: wrap; align-items: center; gap: 18px; }
  svg text { font-family: inherit; }
  .note { color: var(--muted); font-size: 11px; margin-top: 8px; }
</style>
</head>
<body>
<header>
  <div>
    <h1>ShopSphere Management Dashboard</h1>
    <div class="sub">Unified E-Commerce Data Integration Platform &bull; Live snapshot from MySQL <code id="dbName"></code> &bull; Refreshed: <span id="genAt"></span></div>
  </div>
  <div class="badge">LIVE MYSQL SNAPSHOT &bull; NO DOUBLE-COUNTING</div>
</header>

<div class="container">
  <!-- 5 Interactive Filters -->
  <div class="filters">
    <div><label>Date From</label><input type="date" id="fFrom" /></div>
    <div><label>Date To</label><input type="date" id="fTo" /></div>
    <div><label>Source System</label><select id="fSource"><option value="">All Channels</option></select></div>
    <div><label>City</label><select id="fCity"><option value="">All Cities</option></select></div>
    <div><label>Product Category</label><select id="fCat"><option value="">All Categories</option></select></div>
    <div><label>Order Status</label><select id="fStatus"><option value="">All Statuses</option></select></div>
    <div class="chk-wrap"><input type="checkbox" id="fIncNullDate" checked /><span>Include Missing Dates</span></div>
    <div><button id="btnReset">Reset Filters</button></div>
  </div>

  <!-- 6 Executive KPI Cards -->
  <div class="kpis">
    <div class="kpi"><div class="lbl">Total Orders</div><div class="val" id="kOrders">0</div><div class="hint" id="kOrdersHint"></div></div>
    <div class="kpi teal"><div class="lbl">Gross Valid Order Value</div><div class="val" id="kRev">INR 0</div><div class="hint" id="kRevHint"></div></div>
    <div class="kpi purple"><div class="lbl">Successful Payments</div><div class="val" id="kPaid">INR 0</div><div class="hint" id="kPaidHint"></div></div>
    <div class="kpi"><div class="lbl">Total Customers</div><div class="val" id="kCust">0</div><div class="hint" id="kCustHint"></div></div>
    <div class="kpi amber"><div class="lbl">Total Products</div><div class="val" id="kProd">0</div><div class="hint" id="kProdHint"></div></div>
    <div class="kpi coral"><div class="lbl">Reconciliation Issues</div><div class="val" id="kRecon">0</div><div class="hint" id="kReconHint"></div></div>
  </div>

  <div class="tabs">
    <button class="tab active" data-tab="sales">Sales Performance</button>
    <button class="tab" data-tab="products">Product Performance</button>
    <button class="tab" data-tab="customers">Customer Performance</button>
    <button class="tab" data-tab="paydel">Payments &amp; Delivery</button>
    <button class="tab" data-tab="recon">Reconciliation Engine</button>
    <button class="tab" data-tab="orders">Order Explorer</button>
  </div>

  <!-- SALES -->
  <div class="section active" id="tab-sales">
    <div class="grid-2">
      <div class="card"><h3>Website vs Mobile Sales</h3><div id="chartChannel"></div></div>
      <div class="card"><h3>Order Status Distribution</h3><div id="chartOrderStatus" class="donut-wrap"></div></div>
    </div>
    <div class="grid-2">
      <div class="card"><h3>Monthly Revenue Trend (Dated Orders)</h3><div id="chartMonthly"></div><div class="note" id="monthlyNote"></div></div>
      <div class="card"><h3>Daily Revenue Trend (Latest 18 Dated Days)</h3><div id="chartDaily"></div></div>
    </div>
  </div>

  <!-- PRODUCTS -->
  <div class="section" id="tab-products">
    <div class="grid-2">
      <div class="card"><h3>Top 10 Selling Products (Revenue)</h3><div id="chartTopProd"></div></div>
      <div class="card"><h3>Category-wise Revenue</h3><div id="chartCategory"></div></div>
    </div>
    <div class="grid-2">
      <div class="card"><h3>Product Sales Quantity (Top 10)</h3><div id="chartProdQty"></div></div>
      <div class="card"><h3>Low-Stock Products (Stock &le; 20)</h3><div class="tbl-wrap"><table id="tblLowStock"></table></div></div>
    </div>
  </div>

  <!-- CUSTOMERS -->
  <div class="section" id="tab-customers">
    <div class="grid-2">
      <div class="card"><h3>Top 10 Customers by Purchase Value</h3><div id="chartTopCust"></div></div>
      <div class="card"><h3>City-wise Sales</h3><div id="chartCity"></div></div>
    </div>
    <div class="card"><h3>Repeat Customer Analysis (&gt; 1 Order in Filtered Set)</h3><div class="tbl-wrap"><table id="tblRepeat"></table></div></div>
  </div>

  <!-- PAYMENTS & DELIVERY -->
  <div class="section" id="tab-paydel">
    <div class="grid-2">
      <div class="card"><h3>Payment Method Summary (All DB Transactions)</h3><div id="chartPayMethod"></div></div>
      <div class="card"><h3>Payment Status Distribution</h3><div id="chartPayStatus" class="donut-wrap"></div></div>
    </div>
    <div class="grid-2">
      <div class="card"><h3>Delivery Status Distribution</h3><div id="chartDelivStatus" class="donut-wrap"></div></div>
      <div class="card"><h3>Delivered vs Returned (Orders &amp; Deliveries)</h3><div id="chartDelVsRet"></div></div>
    </div>
  </div>

  <!-- RECONCILIATION -->
  <div class="section" id="tab-recon">
    <div class="card" style="margin-bottom:14px;"><h3>Reconciliation Issues Summary (All 6 Checks)</h3><div id="chartRecon"></div></div>
    <div class="card"><h3>Detailed Reconciliation Exception Log</h3><div class="tbl-wrap"><table id="tblRecon"></table></div></div>
  </div>

  <!-- ORDER EXPLORER -->
  <div class="section" id="tab-orders">
    <div class="card"><h3>Filtered Order Explorer (<span id="orderExpCount">0</span> rows)</h3><div class="tbl-wrap"><table id="tblOrders"></table></div></div>
  </div>
</div>

<script>
const DATA = __DATA_PAYLOAD__;
const COLORS = ["#3b82f6","#14b8a6","#f59e0b","#f43f5e","#8b5cf6","#38bdf8","#22c55e","#fb923c"];
const inr = v => "INR " + Number(v||0).toLocaleString("en-IN", {minimumFractionDigits:2, maximumFractionDigits:2});
const inr0 = v => "INR " + Math.round(Number(v||0)).toLocaleString("en-IN");

document.getElementById("dbName").textContent = DATA.meta.database;
document.getElementById("genAt").textContent = DATA.meta.generated_at;

function fillSelect(id, vals) {
  const sel = document.getElementById(id);
  [...new Set(vals.filter(Boolean))].sort().forEach(v => {
    const o = document.createElement("option"); o.value = v; o.textContent = v; sel.appendChild(o);
  });
}
fillSelect("fSource", DATA.orders.map(r => r.source_system));
fillSelect("fCity", DATA.orders.map(r => r.city));
fillSelect("fCat", DATA.orders.map(r => r.category));
fillSelect("fStatus", DATA.orders.map(r => r.order_status));

function renderBars(elId, items, fmtFn=inr0, color="#3b82f6") {
  const el = document.getElementById(elId);
  if (!items.length) { el.innerHTML = '<div class="note">No matching records.</div>'; return; }
  const max = Math.max(...items.map(i => i.val), 1);
  el.innerHTML = items.map((it, idx) => `
    <div class="bar-row" title="${it.label}: ${fmtFn(it.val)}">
      <div class="name">${it.label}</div>
      <div class="bar-track"><div class="bar-fill" style="width:${(it.val/max*100).toFixed(1)}%;background:${it.color || color}"></div></div>
      <div class="bar-val">${fmtFn(it.val)}</div>
    </div>`).join("");
}

function renderDonut(elId, items) {
  const el = document.getElementById(elId);
  const total = items.reduce((s, i) => s + i.val, 0);
  if (!total) { el.innerHTML = '<div class="note">No matching records.</div>'; return; }
  const r = 64, cx = 80, cy = 80, c = 2 * Math.PI * r;
  let offset = 0;
  const circles = items.map((it, i) => {
    const frac = it.val / total;
    const dash = frac * c;
    const svg = `<circle r="${r}" cx="${cx}" cy="${cy}" fill="transparent" stroke="${COLORS[i%COLORS.length]}"
      stroke-width="26" stroke-dasharray="${dash} ${c}" stroke-dashoffset="${-offset}" transform="rotate(-90 ${cx} ${cy})"></circle>`;
    offset += dash;
    return svg;
  }).join("");
  const legend = items.map((it, i) =>
    `<div><span class="dot" style="background:${COLORS[i%COLORS.length]}"></span>${it.label}: <b>${it.val}</b> (${(it.val/total*100).toFixed(1)}%)</div>`
  ).join("");
  el.innerHTML = `<svg width="160" height="160" viewBox="0 0 160 160">${circles}
    <text x="80" y="77" text-anchor="middle" fill="#f1f5f9" font-size="18" font-weight="700">${total}</text>
    <text x="80" y="94" text-anchor="middle" fill="#94a3b8" font-size="10">TOTAL</text></svg>
    <div style="display:flex;flex-direction:column;gap:5px;font-size:12px;">${legend}</div>`;
}

function renderLineSVG(elId, pts, color="#3b82f6") {
  const el = document.getElementById(elId);
  if (!pts.length) { el.innerHTML = '<div class="note">No dated orders match the current filter.</div>'; return; }
  const W = 540, H = 210, padL = 64, padR = 16, padT = 18, padB = 42;
  const max = Math.max(...pts.map(p => p.val), 1);
  const xStep = pts.length > 1 ? (W - padL - padR) / (pts.length - 1) : 0;
  const coords = pts.map((p, i) => ({
    x: pts.length > 1 ? padL + i * xStep : (W + padL - padR) / 2,
    y: H - padB - (p.val / max) * (H - padT - padB),
    ...p
  }));
  const poly = coords.map(c => `${c.x.toFixed(1)},${c.y.toFixed(1)}`).join(" ");
  const dots = coords.map(c => `<circle cx="${c.x}" cy="${c.y}" r="3.8" fill="${color}"><title>${c.label}: ${inr0(c.val)}</title></circle>`).join("");
  const labelEvery = Math.max(1, Math.ceil(coords.length / 8));
  const xLabels = coords.filter((_, i) => i % labelEvery === 0).map(c =>
    `<text x="${c.x}" y="${H - 12}" text-anchor="middle" fill="#94a3b8" font-size="9">${c.label}</text>`
  ).join("");
  const grid = [0, 0.5, 1].map(f => {
    const y = H - padB - f * (H - padT - padB);
    return `<line x1="${padL}" y1="${y}" x2="${W-padR}" y2="${y}" stroke="#334155" stroke-dasharray="3,3"/>
            <text x="${padL-6}" y="${y+3}" text-anchor="end" fill="#94a3b8" font-size="9">${Math.round(max*f).toLocaleString("en-IN")}</text>`;
  }).join("");
  el.innerHTML = `<svg viewBox="0 0 ${W} ${H}" style="width:100%;height:auto;">${grid}
    <polyline fill="none" stroke="${color}" stroke-width="2.5" points="${poly}"/>${dots}${xLabels}</svg>`;
}

function groupSum(arr, keyFn, valFn) {
  const m = new Map();
  arr.forEach(r => { const k = keyFn(r); m.set(k, (m.get(k)||0) + valFn(r)); });
  return [...m.entries()].map(([label, val]) => ({label, val}));
}

function getFilteredOrders() {
  const from = document.getElementById("fFrom").value;
  const to = document.getElementById("fTo").value;
  const src = document.getElementById("fSource").value;
  const city = document.getElementById("fCity").value;
  const cat = document.getElementById("fCat").value;
  const st = document.getElementById("fStatus").value;
  const incNull = document.getElementById("fIncNullDate").checked;
  return DATA.orders.filter(r => {
    if (src && r.source_system !== src) return false;
    if (city && r.city !== city) return false;
    if (cat && r.category !== cat) return false;
    if (st && r.order_status !== st) return false;
    if (!r.order_date) { if (!incNull && (from || to)) return false; }
    else {
      if (from && r.order_date < from) return false;
      if (to && r.order_date > to) return false;
    }
    return true;
  });
}

function renderAll() {
  const ords = getFilteredOrders();
  const orderIds = new Set(ords.map(r => r.order_id));
  const grossVal = ords.reduce((s, r) => s + Number(r.valid_order_value||0), 0);
  const netVal = ords.filter(r => !["Cancelled","Returned"].includes(r.order_status)).reduce((s, r) => s + Number(r.valid_order_value||0), 0);
  const paidVal = ords.reduce((s, r) => s + Number(r.paid_amount||0), 0);
  const filtRecon = DATA.reconciliation.filter(r => !r.order_id || orderIds.has(r.order_id));
  const custSet = new Set(ords.map(r => r.customer_id).filter(Boolean));
  const prodSet = new Set(ords.map(r => r.product_id).filter(Boolean));

  document.getElementById("kOrders").textContent = ords.length;
  document.getElementById("kOrdersHint").textContent = `Active: ${ords.filter(r=>!["Cancelled","Returned"].includes(r.order_status)).length} | Cancelled: ${ords.filter(r=>r.order_status==="Cancelled").length}`;
  document.getElementById("kRev").textContent = inr0(grossVal);
  document.getElementById("kRevHint").textContent = `Net Active: ${inr0(netVal)}`;
  document.getElementById("kPaid").textContent = inr0(paidVal);
  document.getElementById("kPaidHint").textContent = `All-DB w/ 4 orphans: +${inr0(DATA.meta.orphan_success_amount)}`;
  document.getElementById("kCust").textContent = custSet.size;
  document.getElementById("kCustHint").textContent = `Master profiles: ${DATA.meta.total_customers_master}`;
  document.getElementById("kProd").textContent = prodSet.size;
  document.getElementById("kProdHint").textContent = `Master catalog: ${DATA.meta.total_products_master}`;
  document.getElementById("kRecon").textContent = filtRecon.length;
  document.getElementById("kReconHint").textContent = `Across 6 checks (incl. ${DATA.meta.orphan_payments_count} orphans)`;

  // Sales tab
  renderBars("chartChannel", groupSum(ords, r => r.source_system, r => r.valid_order_value).sort((a,b)=>b.val-a.val).map((x,i)=>({...x, color:COLORS[i]})));
  renderDonut("chartOrderStatus", groupSum(ords, r => r.order_status, () => 1).sort((a,b)=>b.val-a.val));

  const dated = ords.filter(r => r.order_date);
  const missingCnt = ords.length - dated.length;
  const monthly = groupSum(dated, r => r.order_date.slice(0,7), r => r.valid_order_value).sort((a,b)=>a.label.localeCompare(b.label));
  renderLineSVG("chartMonthly", monthly, "#14b8a6");
  document.getElementById("monthlyNote").textContent = `Dated orders shown: ${dated.length} | Missing order_date excluded from trendline: ${missingCnt} orders.`;
  const daily = groupSum(dated, r => r.order_date, r => r.valid_order_value).sort((a,b)=>a.label.localeCompare(b.label)).slice(-18);
  renderLineSVG("chartDaily", daily, "#3b82f6");

  // Products tab
  renderBars("chartTopProd", groupSum(ords, r => r.product_name, r => r.valid_order_value).sort((a,b)=>b.val-a.val).slice(0,10), inr0, "#3b82f6");
  renderBars("chartCategory", groupSum(ords, r => r.category, r => r.valid_order_value).sort((a,b)=>b.val-a.val), inr0, "#14b8a6");
  renderBars("chartProdQty", groupSum(ords, r => r.product_name, r => r.units_sold).sort((a,b)=>b.val-a.val).slice(0,10), v => v + " units", "#f59e0b");
  const lowStock = DATA.products.filter(p => Number(p.stock_quantity) <= 20).sort((a,b)=>a.stock_quantity-b.stock_quantity);
  document.getElementById("tblLowStock").innerHTML = "<thead><tr><th>ID</th><th>Product</th><th>Category</th><th>Stock</th><th>Units Sold</th></tr></thead><tbody>" +
    lowStock.map(p => `<tr><td>${p.product_id}</td><td>${p.product_name}</td><td>${p.category}</td><td><b>${p.stock_quantity}</b></td><td>${p.units_sold}</td></tr>`).join("") + "</tbody>";

  // Customers tab
  renderBars("chartTopCust", groupSum(ords.filter(r=>r.customer_id), r => `${r.customer_name} (${r.customer_id})`, r => r.valid_order_value).sort((a,b)=>b.val-a.val).slice(0,10), inr0, "#8b5cf6");
  renderBars("chartCity", groupSum(ords, r => r.city, r => r.valid_order_value).sort((a,b)=>b.val-a.val), inr0, "#f59e0b");
  const custMap = new Map();
  ords.filter(r => r.customer_id).forEach(r => {
    const k = r.customer_id;
    const cur = custMap.get(k) || {id:k, name:r.customer_name, city:r.city, cnt:0, val:0};
    cur.cnt += 1; cur.val += Number(r.valid_order_value||0); custMap.set(k, cur);
  });
  const repeats = [...custMap.values()].filter(c => c.cnt > 1).sort((a,b)=>b.cnt-a.cnt || b.val-a.val);
  document.getElementById("tblRepeat").innerHTML = "<thead><tr><th>Customer ID</th><th>Name</th><th>City</th><th>Orders</th><th>Purchase Value</th></tr></thead><tbody>" +
    repeats.map(c => `<tr><td>${c.id}</td><td>${c.name}</td><td>${c.city}</td><td><b>${c.cnt}</b></td><td>${inr(c.val)}</td></tr>`).join("") + "</tbody>";

  // Payments & Delivery (full DB transactions)
  renderBars("chartPayMethod", groupSum(DATA.payments, r => r.payment_method, r => Number(r.payment_amount||0)).sort((a,b)=>b.val-a.val), inr0, "#14b8a6");
  renderDonut("chartPayStatus", groupSum(DATA.payments, r => r.payment_status, () => 1).sort((a,b)=>b.val-a.val));
  renderDonut("chartDelivStatus", groupSum(DATA.deliveries, r => r.delivery_status, () => 1).sort((a,b)=>b.val-a.val));
  renderBars("chartDelVsRet", [
    {label:"Orders: Delivered", val: ords.filter(r=>r.order_status==="Delivered").length, color:"#14b8a6"},
    {label:"Orders: Returned", val: ords.filter(r=>r.order_status==="Returned").length, color:"#f43f5e"},
    {label:"Deliveries: Delivered", val: DATA.deliveries.filter(d=>d.delivery_status==="Delivered").length, color:"#3b82f6"},
    {label:"Deliveries: Returned", val: DATA.deliveries.filter(d=>d.delivery_status==="Returned").length, color:"#f59e0b"},
  ], v => v + " records");

  // Reconciliation tab
  renderBars("chartRecon", groupSum(filtRecon, r => r.issue_category, () => 1).sort((a,b)=>b.val-a.val), v => v + " issues", "#f43f5e");
  document.getElementById("tblRecon").innerHTML = "<thead><tr><th>Issue ID</th><th>Category</th><th>Severity</th><th>Order Ref</th><th>Payment ID</th><th>Order Amt</th><th>Paid Amt</th><th>Description</th></tr></thead><tbody>" +
    filtRecon.map(r => `<tr><td>${r.issue_id}</td><td>${r.issue_category}</td><td><span class="sev ${r.severity}">${r.severity}</span></td><td>${r.source_order_id||""}</td><td>${r.payment_id||""}</td><td>${inr(r.order_amount)}</td><td>${inr(r.payment_amount)}</td><td>${r.issue_description}</td></tr>`).join("") + "</tbody>";

  // Order Explorer tab
  document.getElementById("orderExpCount").textContent = ords.length;
  document.getElementById("tblOrders").innerHTML = "<thead><tr><th>Order ID</th><th>Source Ref</th><th>Channel</th><th>Date</th><th>Status</th><th>Customer</th><th>City</th><th>Category</th><th>Order Value</th><th>Paid</th></tr></thead><tbody>" +
    ords.map(r => `<tr><td>${r.order_id}</td><td>${r.source_order_id}</td><td>${r.source_system}</td><td>${r.order_date||"NULL"}</td><td>${r.order_status}</td><td>${r.customer_name}</td><td>${r.city}</td><td>${r.category}</td><td>${inr(r.valid_order_value)}</td><td>${inr(r.paid_amount)}</td></tr>`).join("") + "</tbody>";
}

["fFrom","fTo","fSource","fCity","fCat","fStatus","fIncNullDate"].forEach(id => {
  document.getElementById(id).addEventListener("change", renderAll);
});
document.getElementById("btnReset").addEventListener("click", () => {
  ["fFrom","fTo","fSource","fCity","fCat","fStatus"].forEach(id => document.getElementById(id).value = "");
  document.getElementById("fIncNullDate").checked = true;
  renderAll();
});
document.querySelectorAll(".tab").forEach(btn => {
  btn.addEventListener("click", () => {
    document.querySelectorAll(".tab").forEach(t => t.classList.remove("active"));
    document.querySelectorAll(".section").forEach(s => s.classList.remove("active"));
    btn.classList.add("active");
    document.getElementById("tab-" + btn.dataset.tab).classList.add("active");
  });
});
renderAll();
</script>
</body>
</html>
"""


def build_excel_dashboard(bundle: dict, out_path: Path) -> None:
    """Create executive Excel dashboard workbook using xlsxwriter with native charts."""
    orders_df = bundle["orders_fact_df"].copy()
    products_df = bundle["products_df"].copy()
    payments_df = bundle["payments_df"].copy()
    deliveries_df = bundle["deliveries_df"].copy()
    recon_df = bundle["recon_df"].copy()
    meta = bundle["json_payload"]["meta"]

    # Ensure numeric types for Excel charts/formulas
    for col in ("units_sold", "valid_order_value", "paid_amount", "refunded_amount", "negative_line_amount"):
        orders_df[col] = pd.to_numeric(orders_df[col], errors="coerce").fillna(0)
    for col in ("unit_price", "stock_quantity", "units_sold", "gross_revenue"):
        products_df[col] = pd.to_numeric(products_df[col], errors="coerce").fillna(0)
    payments_df["payment_amount"] = pd.to_numeric(payments_df["payment_amount"], errors="coerce").fillna(0)

    wb = xlsxwriter.Workbook(str(out_path))

    # Formats
    title_fmt = wb.add_format({"bold": True, "font_size": 18, "font_color": "white", "bg_color": "#1B365D", "valign": "vcenter", "indent": 1})
    sub_fmt = wb.add_format({"font_size": 10, "font_color": "#E2E8F0", "bg_color": "#1B365D", "valign": "vcenter", "indent": 1})
    kpi_lbl = wb.add_format({"bold": True, "font_size": 9, "font_color": "#475569", "bg_color": "#F1F5F9", "top": 2, "top_color": "#1B365D", "left": 1, "right": 1, "border_color": "#CBD5E1", "align": "center"})
    kpi_num = wb.add_format({"bold": True, "font_size": 16, "font_color": "#0F172A", "bg_color": "#F1F5F9", "bottom": 1, "left": 1, "right": 1, "border_color": "#CBD5E1", "align": "center", "num_format": "#,##0"})
    kpi_inr = wb.add_format({"bold": True, "font_size": 15, "font_color": "#0F766E", "bg_color": "#F1F5F9", "bottom": 1, "left": 1, "right": 1, "border_color": "#CBD5E1", "align": "center", "num_format": '"INR "#,##0.00'})
    kpi_red = wb.add_format({"bold": True, "font_size": 16, "font_color": "#BE123C", "bg_color": "#FFF1F2", "bottom": 1, "left": 1, "right": 1, "border_color": "#FECDD3", "align": "center", "num_format": "#,##0"})
    hdr_fmt = wb.add_format({"bold": True, "font_color": "white", "bg_color": "#1B365D", "border": 1, "border_color": "#CBD5E1"})
    cell_fmt = wb.add_format({"border": 1, "border_color": "#E2E8F0"})
    money_fmt = wb.add_format({"border": 1, "border_color": "#E2E8F0", "num_format": "#,##0.00"})
    crit_fmt = wb.add_format({"bg_color": "#FEE2E2", "font_color": "#991B1B", "bold": True, "border": 1, "border_color": "#FECACA"})
    high_fmt = wb.add_format({"bg_color": "#FEF3C7", "font_color": "#92400E", "bold": True, "border": 1, "border_color": "#FDE68A"})

    def write_df_sheet(name: str, df: pd.DataFrame, money_cols: set = set(), severity_col: str | None = None):
        ws = wb.add_worksheet(name)
        ws.freeze_panes(1, 0)
        for c_idx, col_name in enumerate(df.columns):
            ws.write(0, c_idx, col_name, hdr_fmt)
        for r_idx, (_, row) in enumerate(df.iterrows(), start=1):
            for c_idx, col_name in enumerate(df.columns):
                val = row[col_name]
                if pd.isna(val):
                    ws.write(r_idx, c_idx, "", cell_fmt)
                elif col_name in money_cols:
                    ws.write_number(r_idx, c_idx, float(val), money_fmt)
                elif severity_col and col_name == severity_col:
                    fmt = crit_fmt if val == "CRITICAL" else (high_fmt if val == "HIGH" else cell_fmt)
                    ws.write(r_idx, c_idx, str(val), fmt)
                elif isinstance(val, (int, float)) and not isinstance(val, bool):
                    ws.write_number(r_idx, c_idx, float(val), cell_fmt)
                else:
                    ws.write(r_idx, c_idx, str(val), cell_fmt)
        ws.autofilter(0, 0, max(len(df), 1), len(df.columns) - 1)
        for c_idx, col_name in enumerate(df.columns):
            max_len = max([len(str(col_name))] + [len(str(v)) for v in df[col_name].head(60).tolist()])
            ws.set_column(c_idx, c_idx, min(max_len + 3, 42))
        return ws

    # Create Executive Dashboard sheet first
    dash = wb.add_worksheet("Executive Dashboard")
    dash.hide_gridlines(2)
    dash.set_column("A:L", 16)
    dash.set_row(0, 32)
    dash.set_row(1, 18)
    dash.merge_range("A1:L1", "ShopSphere E-Commerce Management Dashboard", title_fmt)
    dash.merge_range("A2:L2", f"Source: Live MySQL ({meta['database']})  |  Generated: {meta['generated_at']}  |  Filterable raw data in Order_Data & Reconciliation tabs", sub_fmt)

    # 6 KPI cards using live Excel formulas referencing data sheets
    cards = [
        ("A", "B", "TOTAL ORDERS", f"=COUNTA(Order_Data!A2:A{len(orders_df)+1})", kpi_num),
        ("C", "D", "GROSS ORDER VALUE", f"=SUM(Order_Data!N2:N{len(orders_df)+1})", kpi_inr),
        ("E", "F", "MATCHED SUCCESS PAID", f"=SUM(Order_Data!P2:P{len(orders_df)+1})", kpi_inr),
        ("G", "H", "TOTAL CUSTOMERS", f"={meta['total_customers_master']}", kpi_num),
        ("I", "J", "TOTAL PRODUCTS", f"={meta['total_products_master']}", kpi_num),
        ("K", "L", "RECONCILIATION ISSUES", f"=COUNTA(Reconciliation!A2:A{len(recon_df)+1})", kpi_red),
    ]
    dash.set_row(3, 20)
    dash.set_row(4, 34)
    for c1, c2, lbl, formula, vfmt in cards:
        dash.merge_range(f"{c1}4:{c2}4", lbl, kpi_lbl)
        dash.merge_range(f"{c1}5:{c2}5", formula, vfmt)

    # Write supporting data sheets
    write_df_sheet("Order_Data", orders_df, {"valid_order_value", "negative_line_amount", "paid_amount", "refunded_amount"})
    write_df_sheet("Reconciliation", recon_df, {"order_amount", "payment_amount", "amount_difference"}, severity_col="severity")
    write_df_sheet("Products", products_df, {"unit_price", "gross_revenue"})
    write_df_sheet("Payments", payments_df, {"payment_amount"})
    write_df_sheet("Deliveries", deliveries_df)

    # Build clean chart source sheet (Chart_Data)
    cd = wb.add_worksheet("Chart_Data")
    ch_agg = orders_df.groupby("source_system", as_index=False)[["valid_order_value", "paid_amount"]].sum()
    cat_agg = orders_df.groupby("category", as_index=False)["valid_order_value"].sum().sort_values("valid_order_value", ascending=False)
    city_agg = orders_df.groupby("city", as_index=False)["valid_order_value"].sum().sort_values("valid_order_value", ascending=False)
    pm_agg = payments_df.groupby("payment_method", as_index=False)["payment_amount"].sum().sort_values("payment_amount", ascending=False)
    rec_agg = recon_df.groupby("issue_category", as_index=False).size().rename(columns={"size": "count"}).sort_values("count", ascending=False)
    top_prod = products_df.sort_values("gross_revenue", ascending=False).head(10)

    def put_tbl(col_start: int, title: str, df_small: pd.DataFrame):
        cd.write(0, col_start, title, hdr_fmt)
        for i, cname in enumerate(df_small.columns):
            cd.write(1, col_start + i, cname, hdr_fmt)
        for r, (_, row) in enumerate(df_small.iterrows(), start=2):
            for i, val in enumerate(row):
                cd.write(r, col_start + i, float(val) if isinstance(val, (int, float)) else str(val), cell_fmt)

    put_tbl(0, "Channel Sales", ch_agg)
    put_tbl(4, "Category Sales", cat_agg)
    put_tbl(7, "City Sales", city_agg)
    put_tbl(10, "Payment Methods", pm_agg)
    put_tbl(13, "Reconciliation Summary", rec_agg)
    put_tbl(16, "Top 10 Products", top_prod[["product_name", "gross_revenue"]])

    # Chart 1: Website vs Mobile
    c1 = wb.add_chart({"type": "column"})
    c1.add_series({"name": "Gross Order Value", "categories": ["Chart_Data", 2, 0, 1 + len(ch_agg), 0], "values": ["Chart_Data", 2, 1, 1 + len(ch_agg), 1], "fill": {"color": "#2E6FBF"}})
    c1.add_series({"name": "Matched Paid", "categories": ["Chart_Data", 2, 0, 1 + len(ch_agg), 0], "values": ["Chart_Data", 2, 2, 1 + len(ch_agg), 2], "fill": {"color": "#1F9D8B"}})
    c1.set_title({"name": "Website vs Mobile Sales (INR)"})
    c1.set_size({"width": 560, "height": 290})
    dash.insert_chart("A7", c1)

    # Chart 2: Category Sales
    c2 = wb.add_chart({"type": "bar"})
    c2.add_series({"name": "Gross Revenue", "categories": ["Chart_Data", 2, 4, 1 + len(cat_agg), 4], "values": ["Chart_Data", 2, 5, 1 + len(cat_agg), 5], "fill": {"color": "#1F9D8B"}})
    c2.set_title({"name": "Category-wise Gross Order Value (INR)"})
    c2.set_legend({"none": True})
    c2.set_size({"width": 560, "height": 290})
    dash.insert_chart("G7", c2)

    # Chart 3: Top 10 Products
    c3 = wb.add_chart({"type": "bar"})
    c3.add_series({"name": "Revenue", "categories": ["Chart_Data", 2, 16, 1 + len(top_prod), 16], "values": ["Chart_Data", 2, 17, 1 + len(top_prod), 17], "fill": {"color": "#1B365D"}})
    c3.set_title({"name": "Top 10 Products by Revenue (INR)"})
    c3.set_legend({"none": True})
    c3.set_size({"width": 560, "height": 300})
    dash.insert_chart("A23", c3)

    # Chart 4: City Sales
    c4 = wb.add_chart({"type": "bar"})
    c4.add_series({"name": "Gross Value", "categories": ["Chart_Data", 2, 7, 1 + len(city_agg), 7], "values": ["Chart_Data", 2, 8, 1 + len(city_agg), 8], "fill": {"color": "#E09F3E"}})
    c4.set_title({"name": "City-wise Gross Order Value (INR)"})
    c4.set_legend({"none": True})
    c4.set_size({"width": 560, "height": 300})
    dash.insert_chart("G23", c4)

    # Chart 5: Payment Methods
    c5 = wb.add_chart({"type": "doughnut"})
    c5.add_series({"name": "Amount", "categories": ["Chart_Data", 2, 10, 1 + len(pm_agg), 10], "values": ["Chart_Data", 2, 11, 1 + len(pm_agg), 11]})
    c5.set_title({"name": "Payment Amount by Method"})
    c5.set_size({"width": 560, "height": 290})
    dash.insert_chart("A40", c5)

    # Chart 6: Reconciliation Issues
    c6 = wb.add_chart({"type": "bar"})
    c6.add_series({"name": "Issues", "categories": ["Chart_Data", 2, 13, 1 + len(rec_agg), 13], "values": ["Chart_Data", 2, 14, 1 + len(rec_agg), 14], "fill": {"color": "#D1495B"}})
    c6.set_title({"name": "Reconciliation Exceptions (All 6 Checks)"})
    c6.set_legend({"none": True})
    c6.set_size({"width": 560, "height": 290})
    dash.insert_chart("G40", c6)

    wb.close()


def main() -> int:
    conn = get_connection()
    try:
        print("Extracting live dashboard data from MySQL:", conn.database)
        bundle = extract_live_data(conn)
    finally:
        conn.close()

    # 1. Interactive HTML Dashboard
    html_path = DASHBOARD_DIR / "index.html"
    payload_json = json.dumps(bundle["json_payload"], ensure_ascii=False)
    html_path.write_text(HTML_TEMPLATE.replace("__DATA_PAYLOAD__", payload_json), encoding="utf-8")
    print(f"Saved interactive HTML dashboard: {html_path}")

    # 2. Executive Excel Dashboard
    xlsx_path = DASHBOARD_DIR / "ShopSphere_Management_Dashboard.xlsx"
    build_excel_dashboard(bundle, xlsx_path)
    print(f"Saved Excel management dashboard: {xlsx_path}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
