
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
REJECTED_DIR = BASE_DIR / "data" / "rejected"

REPORT_DIR = BASE_DIR / "reports" / "member2"

REPORT_DIR.mkdir(parents=True, exist_ok=True)


# ==========================================
# 2. DATASET CONFIGURATION
# ==========================================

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


# ==========================================
# 3. DATASET QUALITY SUMMARY
# ==========================================

dataset_summary = []

for filename, source_dir in files.items():

    original_path = source_dir / filename
    cleaned_path = CLEANED_DIR / filename

    if not original_path.exists():
        print("Original file missing:", original_path)
        continue

    if not cleaned_path.exists():
        print("Cleaned file missing:", cleaned_path)
        continue

    original = pd.read_csv(original_path)
    cleaned = pd.read_csv(cleaned_path)

    duplicate_file = (
        REJECTED_DIR /
        f"{filename.replace('.csv', '')}_duplicates.csv"
    )

    duplicates_removed = 0

    if duplicate_file.exists():
        duplicates_removed = len(
            pd.read_csv(duplicate_file)
        )

    dataset_summary.append({

        "Dataset": filename,

        "Original Records": len(original),

        "Cleaned Records": len(cleaned),

        "Duplicates Removed": duplicates_removed,

        "Missing Values After Cleaning":
            int(cleaned.isnull().sum().sum()),

        "Total Columns": len(cleaned.columns)

    })


dataset_summary_df = pd.DataFrame(dataset_summary)


# ==========================================
# 4. LOAD VALIDATION SUMMARY
# ==========================================

validation_path = REPORT_DIR / "validation_summary.csv"

if validation_path.exists():

    validation_summary = pd.read_csv(validation_path)

else:

    validation_summary = pd.DataFrame(
        columns=["Validation Check", "Count"]
    )


# ==========================================
# 5. LOAD VALIDATION DETAILS
# ==========================================

validation_files = [
    "invalid_customers.csv",
    "invalid_products.csv",
    "invalid_product_mapping.csv",
    "invalid_order_amounts.csv",
    "missing_payments.csv",
    "payment_validation.csv",
    "missing_deliveries.csv",
    "orphan_payments.csv",
    "ambiguous_payments.csv",
    "ambiguous_deliveries.csv"
]

validation_details = {}

for filename in validation_files:

    path = REPORT_DIR / filename

    if path.exists():

        validation_details[
            filename.replace(".csv", "")
        ] = pd.read_csv(path)


# ==========================================
# 6. OVERALL QUALITY SUMMARY
# ==========================================

total_original = dataset_summary_df[
    "Original Records"
].sum()

total_cleaned = dataset_summary_df[
    "Cleaned Records"
].sum()

total_duplicates = dataset_summary_df[
    "Duplicates Removed"
].sum()

total_missing = dataset_summary_df[
    "Missing Values After Cleaning"
].sum()

# Validation counts can overlap.
# This is a sum of reported checks, not unique records.

total_validation_findings = (
    validation_summary["Count"].sum()
    if not validation_summary.empty
    else 0
)

final_summary = pd.DataFrame([{

    "Total Original Records": total_original,

    "Total Cleaned Records": total_cleaned,

    "Total Duplicates Removed": total_duplicates,

    "Total Missing Values After Cleaning": total_missing,

    "Sum Of Validation Findings": total_validation_findings

}])


# ==========================================
# 7. SAVE CSV REPORTS
# ==========================================

dataset_summary_df.to_csv(
    REPORT_DIR / "final_dataset_quality.csv",
    index=False
)

final_summary.to_csv(
    REPORT_DIR / "final_quality_summary.csv",
    index=False
)


# ==========================================
# 8. GENERATE EXCEL REPORT
# ==========================================

excel_file = REPORT_DIR / "Final_Data_Quality_Report.xlsx"

with pd.ExcelWriter(
    excel_file,
    engine="openpyxl"
) as writer:

    final_summary.to_excel(
        writer,
        sheet_name="Overall Summary",
        index=False
    )

    dataset_summary_df.to_excel(
        writer,
        sheet_name="Dataset Summary",
        index=False
    )

    validation_summary.to_excel(
        writer,
        sheet_name="Validation Summary",
        index=False
    )

    for sheet_name, df in validation_details.items():

        df.to_excel(
            writer,
            sheet_name=sheet_name[:31],
            index=False
        )


# ==========================================
# 9. DISPLAY RESULTS
# ==========================================

print("\n========================================")
print("FINAL DATA QUALITY REPORT GENERATED")
print("========================================")

print("\nDATASET SUMMARY:")

print(dataset_summary_df.to_string(index=False))

print("\nOVERALL SUMMARY:")

print(final_summary.to_string(index=False))

print("\nExcel report saved at:")
print(excel_file)

print("\nDATA QUALITY REPORT COMPLETED!")
