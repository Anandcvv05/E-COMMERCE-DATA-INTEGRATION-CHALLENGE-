"""
Member 1 - Data Integration Engineer (Tanya)
Script: profile_source_data.py
Purpose:
    Stage 01 - Source Data Discovery
    Loads all six source datasets from data/raw/, inspects columns, inferred
    data types, record counts, missing values, and duplicates, and outputs
    reports/source_data_profiling_report.md.
"""

import csv
import re
from collections import Counter
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
RAW_DIR = BASE_DIR / "data" / "raw"
REPORT_PATH = BASE_DIR / "reports" / "source_data_profiling_report.md"

DATASETS = [
    ("Source 01 - Website Orders", "website_orders.csv", "website_order_id"),
    ("Source 02 - Mobile Application Orders", "mobile_orders.csv", "mobile_order_id"),
    ("Source 03 - Customer Master", "customer_master.csv", "customer_id"),
    ("Source 04 - Product Master", "product_master.csv", "product_id"),
    ("Source 05 - Payment Transactions", "payment_transactions.csv", "payment_id"),
    ("Source 06 - Delivery Information", "delivery_information.csv", "delivery_id"),
]


def infer_column_type(values: list[str]) -> str:
    """Infer a concise data type description from non-empty string values."""
    non_empty = [v.strip() for v in values if v.strip() != ""]
    if not non_empty:
        return "empty/unknown"

    int_pattern = re.compile(r"^-?\d+$")
    float_pattern = re.compile(r"^-?\d+\.\d+$")
    date_patterns = [
        re.compile(r"^\d{4}-\d{2}-\d{2}$"),
        re.compile(r"^\d{2}/\d{2}/\d{4}$"),
        re.compile(r"^\d{2}-\d{2}-\d{4}$"),
    ]

    if all(int_pattern.match(v) for v in non_empty):
        return "integer"
    if all(int_pattern.match(v) or float_pattern.match(v) for v in non_empty):
        return "numeric (decimal)"
    if any(any(p.match(v) for p in date_patterns) for v in non_empty):
        if all(any(p.match(v) for p in date_patterns) for v in non_empty):
            return "date (mixed formats)"
    return "string (text)"


def normalize_mobile(val: str) -> str:
    """Extract trailing 10 digits for duplicate/overlap profiling."""
    digits = re.sub(r"\D", "", val or "")
    return digits[-10:] if len(digits) >= 10 else digits


def profile_dataset(title: str, filename: str, key_col: str) -> dict:
    """Load and profile a single CSV dataset."""
    path = RAW_DIR / filename
    with open(path, "r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        columns = reader.fieldnames or []
        rows = list(reader)

    record_count = len(rows)
    exact_dups = record_count - len({tuple(r[c] for c in columns) for r in rows})
    key_counts = Counter(r[key_col].strip() for r in rows if r[key_col].strip())
    dup_keys = {k: v for k, v in key_counts.items() if v > 1}

    col_profiles = []
    for col in columns:
        vals = [r[col] for r in rows]
        missing = sum(1 for v in vals if v.strip() == "")
        inferred_type = infer_column_type(vals)
        unique_count = len({v.strip() for v in vals if v.strip() != ""})
        col_profiles.append({
            "column": col,
            "inferred_type": inferred_type,
            "missing_count": missing,
            "missing_pct": (missing / record_count * 100) if record_count else 0.0,
            "unique_non_empty": unique_count,
        })

    extra_notes = []
    if filename == "customer_master.csv":
        mob_counts = Counter(normalize_mobile(r["mobile_number"]) for r in rows if r["mobile_number"].strip())
        dup_mobs = sum(1 for _, c in mob_counts.items() if c > 1)
        extra_notes.append(f"Customers sharing normalized 10-digit mobile number: {dup_mobs} distinct numbers")
    if filename in ("website_orders.csv", "mobile_orders.csv"):
        price_col = "unit_price" if filename == "website_orders.csv" else "selling_price"
        dirty_prices = sum(1 for r in rows if any(ch in r[price_col] for ch in ("₹", ",")))
        if dirty_prices:
            extra_notes.append(f"Rows with formatted currency strings in `{price_col}`: {dirty_prices}")

    return {
        "title": title,
        "filename": filename,
        "key_col": key_col,
        "record_count": record_count,
        "column_count": len(columns),
        "exact_duplicate_rows": exact_dups,
        "duplicate_key_count": len(dup_keys),
        "duplicate_key_rows": sum(v - 1 for v in dup_keys.values()),
        "col_profiles": col_profiles,
        "extra_notes": extra_notes,
    }


def main() -> None:
    REPORT_PATH.parent.mkdir(parents=True, exist_ok=True)
    profiles = [profile_dataset(title, fname, key) for title, fname, key in DATASETS]

    lines = [
        "# Source Data Profiling Report (Stage 01)",
        "",
        "**Prepared by:** Member 1 – Tanya (Data Integration Engineer)  ",
        "**Source Directory:** `data/raw/`",
        "",
        "## 1. Dataset Overview",
        "",
        "| Source Dataset | File | Records | Columns | Primary/Business Key | Exact Duplicate Rows | Duplicate Key Records |",
        "|---|---|---:|---:|---|---:|---:|",
    ]

    for p in profiles:
        lines.append(
            f"| {p['title']} | `{p['filename']}` | {p['record_count']} | {p['column_count']} | "
            f"`{p['key_col']}` | {p['exact_duplicate_rows']} | {p['duplicate_key_rows']} |"
        )

    lines.extend([
        "",
        "## 2. Column-Level Schema, Data Types & Missing Value Profile",
        "",
    ])

    for p in profiles:
        lines.append(f"### {p['title']} (`{p['filename']}`)")
        lines.append("")
        lines.append("| Column | Inferred Type | Missing Count | Missing % | Unique Non-Empty |")
        lines.append("|---|---|---:|---:|---:|")
        for cp in p["col_profiles"]:
            lines.append(
                f"| `{cp['column']}` | {cp['inferred_type']} | {cp['missing_count']} | "
                f"{cp['missing_pct']:.2f}% | {cp['unique_non_empty']} |"
            )
        if p["extra_notes"]:
            lines.append("")
            for note in p["extra_notes"]:
                lines.append(f"- **Observation:** {note}")
        lines.append("")

    lines.extend([
        "## 3. Website vs. Mobile Order Structure Comparison",
        "",
        "| Unified Concept | Website Orders (`website_orders.csv`) | Mobile Orders (`mobile_orders.csv`) | Integration Mapping Strategy |",
        "|---|---|---|---|",
        "| Order Identifier | `website_order_id` (`WEB1001`...) | `mobile_order_id` (`MOB2001`...) | Generate `unified_order_id` (`ORD0001`...) and retain `source_order_id` |",
        "| Customer Reference | `customer_id` (`CUST001`...) | `customer_mobile` (varied formats) | Normalize mobile number to 10 digits and match against `customer_master.csv` |",
        "| Product Reference | `product_id` (`PROD101`...) | `item_code` (`ITEM501`...) | Map `item_code` to `product_id` using `data/mapping/product_id_mapping.csv` |",
        "| Order Date | `order_date` (mixed formats) | `purchase_date` (mixed formats) | Combine into `order_date_raw` (standardization handled by Member 2) |",
        "| Quantity | `quantity` | `item_quantity` | Combine into `quantity_raw` |",
        "| Unit Price | `unit_price` | `selling_price` | Combine into `unit_price_raw` |",
        "| Order Status | `order_status` | `status` | Combine into `order_status` |",
        "| Source Channel | *(implicit)* | *(implicit)* | Add `source_system` (`Website` / `Mobile`) |",
        "",
        "## 4. Key Data Quality Findings Handed Over to Member 2",
        "",
        "1. **Duplicate Records:** Exact duplicate order rows exist in both `website_orders.csv` and `mobile_orders.csv`, and duplicate customer profiles exist in `customer_master.csv` under different `customer_id` values.",
        "2. **Mixed Date Formats:** Dates across all transactional tables use mixed formats (`YYYY-MM-DD`, `DD/MM/YYYY`, `DD-MM-YYYY`, `MM/DD/YYYY`).",
        "3. **Numeric Formatting:** Some price values contain currency symbols/commas (`₹`, `,`), and an invalid negative quantity (`-1`) is present in `website_orders.csv`.",
        "4. **Missing & Invalid References:** Some orders have missing `customer_id`/`customer_mobile`, unmatched mobile numbers, or invalid product codes (`PROD999`, `ITEM999`).",
        "5. **Payment & Delivery Gaps:** Some orders lack payment or delivery rows, while `payment_transactions.csv` contains orphan `order_reference` values and mismatched amounts.",
        "",
    ])

    REPORT_PATH.write_text("\n".join(lines), encoding="utf-8")
    print(f"Profiling report written to: {REPORT_PATH}")


if __name__ == "__main__":
    main()
