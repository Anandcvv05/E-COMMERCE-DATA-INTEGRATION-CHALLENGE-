"""
Member 1 - Data Integration Engineer (Tanya)
Script: integrate_orders.py
Purpose:
    Stage 02 - Data Mapping and Integration
    - Loads website_orders.csv, mobile_orders.csv, customer_master.csv, and
      product_id_mapping.csv.
    - Maps website_order_id and mobile_order_id to unified_order_id while
      retaining source_order_id.
    - Maps mobile item_code to central product_id using product_id_mapping.csv.
    - Matches mobile customer_mobile to customer_id using normalized 10-digit
      mobile numbers against customer_master.csv.
    - Combines website and mobile orders into data/integrated/unified_orders.csv
      with a source_system column ('Website' or 'Mobile').
"""

import csv
import re
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parents[2]
RAW_DIR = BASE_DIR / "data" / "raw"
MAPPING_DIR = BASE_DIR / "data" / "mapping"
INTEGRATED_DIR = BASE_DIR / "data" / "integrated"


def normalize_mobile_10(value: str) -> str:
    """Extract trailing 10 digits for customer mobile lookup."""
    digits = re.sub(r"\D", "", value or "")
    return digits[-10:] if len(digits) >= 10 else ""


def load_product_mapping() -> dict[str, str]:
    """Load item_code -> product_id mapping from product_id_mapping.csv."""
    mapping: dict[str, str] = {}
    with open(MAPPING_DIR / "product_id_mapping.csv", "r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            mapping[row["item_code"].strip()] = row["product_id"].strip()
    return mapping


def load_customer_mobile_index() -> dict[str, str]:
    """Build 10-digit mobile -> primary customer_id lookup (first occurrence wins)."""
    index: dict[str, str] = {}
    with open(RAW_DIR / "customer_master.csv", "r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            mob = normalize_mobile_10(row["mobile_number"])
            if mob and mob not in index:
                index[mob] = row["customer_id"].strip()
    return index


def main() -> None:
    INTEGRATED_DIR.mkdir(parents=True, exist_ok=True)
    product_map = load_product_mapping()
    customer_mobile_index = load_customer_mobile_index()

    unified_rows = []
    order_seq = 1

    # Stats for console summary
    web_count = 0
    mob_count = 0
    mob_cust_matched = 0
    mob_cust_unmatched = 0
    mob_prod_mapped = 0
    mob_prod_unmapped = 0

    # 1. Process Website Orders
    with open(RAW_DIR / "website_orders.csv", "r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            web_count += 1
            unified_rows.append({
                "unified_order_id": f"ORD{order_seq:04d}",
                "source_order_id": row["website_order_id"].strip(),
                "source_system": "Website",
                "customer_id": row["customer_id"].strip(),
                "customer_mobile_raw": "",
                "product_id": row["product_id"].strip(),
                "source_product_code": row["product_id"].strip(),
                "order_date": row["order_date"].strip(),
                "quantity": row["quantity"].strip(),
                "unit_price": row["unit_price"].strip(),
                "order_status": row["order_status"].strip(),
            })
            order_seq += 1

    # 2. Process Mobile Orders
    with open(RAW_DIR / "mobile_orders.csv", "r", encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            mob_count += 1
            raw_mobile = row["customer_mobile"].strip()
            norm_mobile = normalize_mobile_10(raw_mobile)
            matched_cust_id = customer_mobile_index.get(norm_mobile, "")
            if matched_cust_id:
                mob_cust_matched += 1
            else:
                mob_cust_unmatched += 1

            item_code = row["item_code"].strip()
            mapped_prod_id = product_map.get(item_code, "")
            if mapped_prod_id:
                mob_prod_mapped += 1
            else:
                mob_prod_unmapped += 1

            unified_rows.append({
                "unified_order_id": f"ORD{order_seq:04d}",
                "source_order_id": row["mobile_order_id"].strip(),
                "source_system": "Mobile",
                "customer_id": matched_cust_id,
                "customer_mobile_raw": raw_mobile,
                "product_id": mapped_prod_id,
                "source_product_code": item_code,
                "order_date": row["purchase_date"].strip(),
                "quantity": row["item_quantity"].strip(),
                "unit_price": row["selling_price"].strip(),
                "order_status": row["status"].strip(),
            })
            order_seq += 1

    output_path = INTEGRATED_DIR / "unified_orders.csv"
    fieldnames = [
        "unified_order_id",
        "source_order_id",
        "source_system",
        "customer_id",
        "customer_mobile_raw",
        "product_id",
        "source_product_code",
        "order_date",
        "quantity",
        "unit_price",
        "order_status",
    ]

    with open(output_path, "w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(unified_rows)

    print(f"Unified Orders Dataset written to: {output_path}")
    print(f"Website rows integrated : {web_count}")
    print(f"Mobile rows integrated  : {mob_count}")
    print(f"Total unified rows      : {len(unified_rows)}")
    print(f"Mobile customer matched : {mob_cust_matched} | unmatched: {mob_cust_unmatched}")
    print(f"Mobile product mapped   : {mob_prod_mapped} | unmapped : {mob_prod_unmapped}")


if __name__ == "__main__":
    main()
