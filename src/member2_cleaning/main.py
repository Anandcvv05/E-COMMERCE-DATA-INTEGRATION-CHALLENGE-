
import pandas as pd
from pathlib import Path

# Project root directory
BASE_DIR = Path(__file__).resolve().parents[2]

# Dataset directories
RAW_DIR = BASE_DIR / "data" / "raw"
MAPPING_DIR = BASE_DIR / "data" / "mapping"
INTEGRATED_DIR = BASE_DIR / "data" / "integrated"

REPORT_DIR = BASE_DIR / "reports" / "member2"
REPORT_DIR.mkdir(parents=True, exist_ok=True)

# Dataset locations
files = {
    "Unified Orders": INTEGRATED_DIR / "unified_orders.csv",
    "Website Orders": RAW_DIR / "website_orders.csv",
    "Mobile Orders": RAW_DIR / "mobile_orders.csv",
    "Customers": RAW_DIR / "customer_master.csv",
    "Products": RAW_DIR / "product_master.csv",
    "Product Mapping": MAPPING_DIR / "product_id_mapping.csv",
    "Payments": RAW_DIR / "payment_transactions.csv",
    "Deliveries": RAW_DIR / "delivery_information.csv"
}

datasets = {}
summary = []

# Load and profile datasets
for name, file_path in files.items():

    try:
        df = pd.read_csv(file_path)
        datasets[name] = df

        print("\n" + "=" * 50)
        print(name)
        print("=" * 50)

        print("Total Records:", len(df))
        print("Total Columns:", len(df.columns))

        print("\nColumns:")
        print(df.columns.tolist())

        print("\nData Types:")
        print(df.dtypes)

        print("\nMissing Values:")
        print(df.isnull().sum())

        print("\nDuplicate Rows:", df.duplicated().sum())

        summary.append({
            "Dataset": name,
            "Total Records": len(df),
            "Total Columns": len(df.columns),
            "Missing Values": df.isnull().sum().sum(),
            "Duplicate Rows": df.duplicated().sum()
        })

    except FileNotFoundError:
        print(f"Dataset not found: {file_path}")

    except Exception as e:
        print(f"Error processing {name}: {e}")

# Generate profiling report
profile_report = pd.DataFrame(summary)

output_file = REPORT_DIR / "data_profiling_report.csv"

profile_report.to_csv(output_file, index=False)

print("\n================================")
print("DATA PROFILING COMPLETED")
print("================================")

print(profile_report.to_string(index=False))
print("\nReport saved:", output_file)
