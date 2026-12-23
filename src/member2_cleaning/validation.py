
import pandas as pd
from pathlib import Path

# ==========================================
# 1. PROJECT DIRECTORIES
# ==========================================

BASE_DIR = Path(__file__).resolve().parents[2]

RAW_DIR = BASE_DIR / "data" / "raw"
MAPPING_DIR = BASE_DIR / "data" / "mapping"
INTEGRATED_DIR = BASE_DIR / "data" / "integrated"
CLEANED_DIR = BASE_DIR / "data" / "cleaned"

REPORT_DIR = BASE_DIR / "reports" / "member2"
REPORT_DIR.mkdir(parents=True, exist_ok=True)


# ==========================================
# 2. LOAD CLEANED DATASETS
# ==========================================

orders = pd.read_csv(CLEANED_DIR / "unified_orders.csv")
customers = pd.read_csv(CLEANED_DIR / "customer_master.csv")
products = pd.read_csv(CLEANED_DIR / "product_master.csv")
payments = pd.read_csv(CLEANED_DIR / "payment_transactions.csv")
deliveries = pd.read_csv(CLEANED_DIR / "delivery_information.csv")
mapping = pd.read_csv(CLEANED_DIR / "product_id_mapping.csv")


# ==========================================
# 3. CUSTOMER REFERENCE VALIDATION
# ==========================================

invalid_customers = orders[
    orders["customer_id"].isna() |
    ~orders["customer_id"].isin(customers["customer_id"])
].copy()

invalid_customers.to_csv(
    REPORT_DIR / "invalid_customers.csv",
    index=False
)


# ==========================================
# 4. PRODUCT REFERENCE VALIDATION
# ==========================================

invalid_products = orders[
    orders["product_id"].isna() |
    ~orders["product_id"].isin(products["product_id"])
].copy()

invalid_products.to_csv(
    REPORT_DIR / "invalid_products.csv",
    index=False
)


# ==========================================
# 5. PRODUCT MAPPING VALIDATION
# ==========================================

mobile_orders = orders[
    orders["source_system"].astype(str).str.lower().str.contains(
        "mobile", na=False
    )
].copy()

invalid_mapping = mobile_orders[
    ~mobile_orders["source_product_code"].isin(
        mapping["item_code"]
    )
].copy()

invalid_mapping.to_csv(
    REPORT_DIR / "invalid_product_mapping.csv",
    index=False
)


# ==========================================
# 6. ORDER AMOUNT VALIDATION
# ==========================================

orders["unit_price"] = pd.to_numeric(
    orders["unit_price"].astype(str).str.replace(
        r"[₹,\s]", "", regex=True
    ),
    errors="coerce"
)

orders["quantity"] = pd.to_numeric(
    orders["quantity"],
    errors="coerce"
)

orders["order_amount"] = (
    orders["unit_price"] * orders["quantity"]
)

invalid_amounts = orders[
    orders["order_amount"].isna() |
    (orders["order_amount"] < 0) |
    (orders["quantity"] <= 0)
].copy()

invalid_amounts.to_csv(
    REPORT_DIR / "invalid_order_amounts.csv",
    index=False
)


# ==========================================
# 7. BUILD SAFE ORDER REFERENCE MAP
# ==========================================

# Direct unified IDs are unambiguous.
# Source IDs are mapped only when they occur once.

reference_map = {}

for order_id in orders["unified_order_id"].dropna().unique():
    reference_map[str(order_id)] = str(order_id)

source_ids = orders["source_order_id"].dropna().astype(str)

source_counts = source_ids.value_counts()

unique_source_ids = set(
    source_counts[source_counts == 1].index
)

for _, row in orders.iterrows():

    source_id = row["source_order_id"]

    if pd.notna(source_id):

        source_id = str(source_id)

        if source_id in unique_source_ids:
            reference_map[source_id] = str(
                row["unified_order_id"]
            )


# Identify ambiguous source references
ambiguous_ids = set(
    source_counts[source_counts > 1].index
)

payments["order_reference"] = (
    payments["order_reference"].astype(str)
)

deliveries["order_reference"] = (
    deliveries["order_reference"].astype(str)
)

payments["unified_order_id"] = (
    payments["order_reference"].map(reference_map)
)

deliveries["unified_order_id"] = (
    deliveries["order_reference"].map(reference_map)
)


# ==========================================
# 8. AMBIGUOUS REFERENCE VALIDATION
# ==========================================

ambiguous_payments = payments[
    payments["order_reference"].isin(ambiguous_ids)
].copy()

ambiguous_deliveries = deliveries[
    deliveries["order_reference"].isin(ambiguous_ids)
].copy()

ambiguous_payments.to_csv(
    REPORT_DIR / "ambiguous_payments.csv",
    index=False
)

ambiguous_deliveries.to_csv(
    REPORT_DIR / "ambiguous_deliveries.csv",
    index=False
)


# ==========================================
# 9. MISSING PAYMENT VALIDATION
# ==========================================

matched_payment_ids = set(
    payments["unified_order_id"].dropna()
)

missing_payments = orders[
    ~orders["unified_order_id"].astype(str).isin(
        matched_payment_ids
    )
].copy()

missing_payments.to_csv(
    REPORT_DIR / "missing_payments.csv",
    index=False
)


# ==========================================
# 10. PAYMENT AMOUNT VALIDATION
# ==========================================

successful_payments = payments[
    payments["payment_status"].astype(str).str.strip().str.lower()
    == "success"
].copy()

payment_totals = successful_payments.groupby(
    "unified_order_id",
    as_index=False
)["payment_amount"].sum()

payment_check = orders.merge(
    payment_totals,
    on="unified_order_id",
    how="left"
)

payment_check["payment_difference"] = (
    payment_check["order_amount"] -
    payment_check["payment_amount"]
)

payment_check["validation_status"] = "MISSING PAYMENT"

payment_check.loc[
    payment_check["payment_amount"].notna() &
    (payment_check["payment_difference"].abs() <= 0.01),
    "validation_status"
] = "MATCH"

payment_check.loc[
    payment_check["payment_amount"].notna() &
    (payment_check["payment_difference"].abs() > 0.01),
    "validation_status"
] = "MISMATCH"

payment_check.to_csv(
    REPORT_DIR / "payment_validation.csv",
    index=False
)


# ==========================================
# 11. MISSING DELIVERY VALIDATION
# ==========================================

matched_delivery_ids = set(
    deliveries["unified_order_id"].dropna()
)

missing_deliveries = orders[
    ~orders["unified_order_id"].astype(str).isin(
        matched_delivery_ids
    )
].copy()

missing_deliveries.to_csv(
    REPORT_DIR / "missing_deliveries.csv",
    index=False
)


# ==========================================
# 12. ORPHAN PAYMENT VALIDATION
# ==========================================

known_order_ids = set(reference_map.keys())

orphan_payments = payments[
    ~payments["order_reference"].isin(known_order_ids)
].copy()

orphan_payments.to_csv(
    REPORT_DIR / "orphan_payments.csv",
    index=False
)


# ==========================================
# 13. VALIDATION SUMMARY
# ==========================================

summary = {
    "Total Orders": len(orders),
    "Invalid Customer References": len(invalid_customers),
    "Invalid Product References": len(invalid_products),
    "Invalid Product Mappings": len(invalid_mapping),
    "Invalid Order Amounts": len(invalid_amounts),
    "Missing Payment Records": len(missing_payments),
    "Payment Mismatches": (
        payment_check["validation_status"] == "MISMATCH"
    ).sum(),
    "Missing Delivery Records": len(missing_deliveries),
    "Orphan Payments": len(orphan_payments),
    "Ambiguous Payments": len(ambiguous_payments),
    "Ambiguous Deliveries": len(ambiguous_deliveries)
}

summary_df = pd.DataFrame(
    list(summary.items()),
    columns=["Validation Check", "Count"]
)

summary_df.to_csv(
    REPORT_DIR / "validation_summary.csv",
    index=False
)


# ==========================================
# 14. DISPLAY RESULTS
# ==========================================

print("\n======================================")
print("DATA VALIDATION COMPLETED")
print("======================================")

print(summary_df.to_string(index=False))

print("\nValidation reports saved in:")
print(REPORT_DIR)
