
import pandas as pd
import re
from pathlib import Path

# =====================================
# 1. PROJECT DIRECTORIES
# =====================================

BASE_DIR = Path(__file__).resolve().parents[2]

RAW_DIR = BASE_DIR / "data" / "raw"
MAPPING_DIR = BASE_DIR / "data" / "mapping"
INTEGRATED_DIR = BASE_DIR / "data" / "integrated"

CLEANED_DIR = BASE_DIR / "data" / "cleaned"
REJECTED_DIR = BASE_DIR / "data" / "rejected"

CLEANED_DIR.mkdir(parents=True, exist_ok=True)
REJECTED_DIR.mkdir(parents=True, exist_ok=True)


# =====================================
# 2. MOBILE NUMBER CLEANING
# =====================================

def clean_mobile(mobile):

    if pd.isna(mobile):
        return pd.NA

    digits = re.sub(r"\D", "", str(mobile))

    if digits.startswith("91") and len(digits) == 12:
        digits = digits[2:]

    if len(digits) == 10 and digits[0] in "6789":
        return digits

    return pd.NA


# =====================================
# 3. PRICE CLEANING
# =====================================

def clean_price(series):

    cleaned = (
        series.astype("string")
        .str.replace(r"[₹,\s]", "", regex=True)
    )

    return pd.to_numeric(cleaned, errors="coerce")


# =====================================
# 4. REMOVE EXACT DUPLICATES
# =====================================

def remove_duplicates(df, dataset_name):

    duplicate_rows = df[
        df.duplicated(keep="first")
    ].copy()

    cleaned_df = df.drop_duplicates().copy()

    if not duplicate_rows.empty:

        duplicate_rows.to_csv(
            REJECTED_DIR / f"{dataset_name}_duplicates.csv",
            index=False
        )

    print(
        f"{dataset_name}: "
        f"{len(duplicate_rows)} duplicates removed"
    )

    return cleaned_df


# =====================================
# 5. DATASET CONFIGURATION
# =====================================

files = {
    "unified_orders.csv": INTEGRATED_DIR,
    "website_orders.csv": RAW_DIR,
    "mobile_orders.csv": RAW_DIR,
    "customer_master.csv": RAW_DIR,
    "product_master.csv": RAW_DIR,
    "product_id_mapping.csv": MAPPING_DIR,
    "payment_transactions.csv": RAW_DIR,
    "delivery_information.csv": RAW_DIR
}

date_columns = {
    "unified_orders.csv": ["order_date"],
    "website_orders.csv": ["order_date"],
    "mobile_orders.csv": ["purchase_date"],
    "customer_master.csv": ["registration_date"],
    "payment_transactions.csv": ["payment_date"],
    "delivery_information.csv": [
        "dispatch_date",
        "delivery_date"
    ]
}


# =====================================
# 6. PROCESS DATASETS
# =====================================

for filename, source_dir in files.items():

    input_path = source_dir / filename

    print("\nProcessing:", filename)

    try:

        df = pd.read_csv(input_path)

        dataset_name = filename.replace(".csv", "")

        # Remove exact duplicates
        df = remove_duplicates(df, dataset_name)

        # Standardise mobile numbers
        mobile_columns = [
            "mobile_number",
            "customer_mobile",
            "customer_mobile_raw"
        ]

        for column in mobile_columns:

            if column in df.columns:
                df[column] = df[column].apply(clean_mobile)

        # Convert prices
        price_columns = [
            "unit_price",
            "selling_price"
        ]

        for column in price_columns:

            if column in df.columns:
                df[column] = clean_price(df[column])

        # Convert quantities
        quantity_columns = [
            "quantity",
            "item_quantity",
            "stock_quantity"
        ]

        for column in quantity_columns:

            if column in df.columns:

                df[column] = pd.to_numeric(
                    df[column],
                    errors="coerce"
                )

        # Standardise dates
        for column in date_columns.get(filename, []):

            if column in df.columns:

                df[column] = pd.to_datetime(
                    df[column],
                    errors="coerce",
                    dayfirst=True
                )

        # Save cleaned dataset
        output_path = CLEANED_DIR / filename

        df.to_csv(output_path, index=False)

        print("Original file:", input_path)
        print("Cleaned records:", len(df))
        print("Saved:", output_path)

    except FileNotFoundError:
        print("File not found:", input_path)

    except Exception as e:
        print("Processing error:", e)


print("\n================================")
print("DATA CLEANING COMPLETED")
print("================================")
