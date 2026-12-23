# ShopSphere – E-Commerce Data Integration Platform

Unified E-Commerce Order and Customer Data Platform built for the Day 03 Data Integration Hackathon.

## Team & Task Ownership

| Member | Name | Role | Scope |
|---|---|---|---|
| Member 1 | **Tanya** | Data Integration Engineer | Source data profiling, ID/customer/product mapping, unified orders integration |
| Member 2 | **Anand** | Python Developer | Data cleaning, standardization, deduplication, payment/delivery validation |
| Member 3 | **Lokeshwar** | Database Engineer | MySQL database `ShopSphere_Ecommerce_DB`, schema, FK/indexes, SQL validation |
| Member 4 | **Jabi** | Data Analyst | Business analysis SQL, order reconciliation engine, Power BI/Excel dashboard |

## Repository Structure

```text
E-COMMERCE-DATA-INTEGRATION-CHALLENGE-/
├── Day_03_Ecommerce_Data_Integration_Hackathon.pdf
├── HANDOVER_MEMBER_2.md
├── README.md
├── data/
│   ├── raw/                  # 6 source CSV datasets
│   ├── mapping/              # Product ID crosswalk (product_id_mapping.csv)
│   └── integrated/           # Unified orders dataset (unified_orders.csv)
├── src/
│   └── member1_integration/  # Member 1 Python scripts (stdlib only)
└── reports/
    ├── source_data_profiling_report.md
    └── data_mapping_document.md
```

## Member 1 Execution Instructions

All Member 1 scripts use Python's standard library (no external dependencies required):

```bash
python src/member1_integration/generate_source_data.py
python src/member1_integration/profile_source_data.py
python src/member1_integration/integrate_orders.py
```

For Member 2's starting instructions, see [HANDOVER_MEMBER_2.md](HANDOVER_MEMBER_2.md).

# Member 2 – Python Data Cleaning, Transformation & Validation

## 1. Overview

As Member 2, I was responsible for data cleaning, transformation, validation and data-quality reporting in the E-Commerce Data Integration Challenge.

The main objective was to improve the quality, consistency and reliability of the integrated e-commerce datasets before passing them to the database and analytics team.

I used Python and Pandas to process datasets, remove duplicate records, standardise data formats, validate references and generate detailed data-quality reports.

## 2. Responsibilities

- Received unified datasets and source datasets from Member 1.
- Identified and removed duplicate records.
- Standardised mobile numbers and date formats.
- Converted prices and quantities into numeric formats.
- Validated customer and product references.
- Validated product ID mappings.
- Calculated order amounts using quantity and unit price.
- Compared payment amounts against order amounts.
- Identified missing payment and delivery records.
- Identified orphan and ambiguous payment references.
- Generated data-quality reports in CSV and Excel formats.

## 3. Technologies Used

| Technology | Purpose |
|---|---|
| Python | Data processing and automation |
| Pandas | Data cleaning and manipulation |
| NumPy | Numerical operations |
| Regular Expressions | Mobile number and price standardisation |
| OpenPyXL | Excel report generation |
| VS Code | Development environment |
| Git & GitHub | Version control and collaboration |

## 4. Project Folder Structure

```text
E-COMMERCE-DATA-INTEGRATION-CHALLENGE/
│
├── data/
│   ├── raw/
│   ├── mapping/
│   ├── integrated/
│   ├── cleaned/
│   └── rejected/
│
├── src/
│   └── member2_cleaning/
│       ├── main.py
│       ├── cleaning.py
│       ├── validation.py
│       ├── quality_report.py
│       └── README.md
│
└── reports/
    └── member2/
        ├── data_profiling_report.csv
        ├── validation_summary.csv
        ├── final_dataset_quality.csv
        ├── final_quality_summary.csv
        ├── Final_Data_Quality_Report.xlsx
        ├── invalid_customers.csv
        ├── invalid_products.csv
        ├── invalid_product_mapping.csv
        ├── invalid_order_amounts.csv
        ├── missing_payments.csv
        ├── payment_validation.csv
        ├── missing_deliveries.csv
        ├── orphan_payments.csv
        ├── ambiguous_payments.csv
        └── ambiguous_deliveries.csv
```

## 5. Python Scripts Description

### main.py – Data Profiling

- Loads all eight datasets.
- Analyses the number of records and columns.
- Identifies missing values.
- Checks duplicate records.
- Displays column names and data types.
- Generates the initial data-profiling report.

### cleaning.py – Data Cleaning

- Removes exact duplicate records.
- Preserves removed duplicate records in the rejected folder.
- Standardises mobile numbers.
- Converts price and quantity columns into numeric formats.
- Standardises date formats.
- Saves processed datasets in the cleaned folder.

### validation.py – Data Validation

- Validates customer references.
- Checks product references.
- Validates product ID mappings.
- Calculates order amounts.
- Identifies missing payment records.
- Compares payment amounts with order amounts.
- Identifies missing delivery records.
- Identifies orphan and ambiguous payment references.
- Generates validation result files.

### quality_report.py – Quality Reporting

- Compares original and cleaned datasets.
- Calculates duplicate records removed.
- Summarises missing values.
- Consolidates validation findings.
- Generates CSV reports.
- Creates a consolidated Excel quality report.

## 6. Execution Commands

Run the following commands from the repository root directory.

**Step 1 – Install dependencies**

```bash
pip install pandas numpy openpyxl
```

**Step 2 – Data profiling**

```bash
python src/member2_cleaning/main.py
```

**Step 3 – Data cleaning**

```bash
python src/member2_cleaning/cleaning.py
```

**Step 4 – Data validation**

```bash
python src/member2_cleaning/validation.py
```

**Step 5 – Generate quality reports**

```bash
python src/member2_cleaning/quality_report.py
```

## 7. Challenges Faced and Solutions

| Challenges | Solutions |
|---|---|
| Duplicate records in order datasets | Used Pandas `drop_duplicates()` and preserved removed records. |
| Inconsistent mobile number formats | Used regular expressions to standardise mobile numbers. |
| Different date formats | Used Pandas date conversion functions. |
| Missing customer and product references | Applied reference validation against master datasets. |
| Payment and order amount mismatches | Calculated order amounts and compared them with payment totals. |
| Missing payment and delivery records | Used reference matching to identify missing records. |
| Different local and GitHub folder paths | Updated file paths using Python `Path`. |

## 8. Deliverables

The following deliverables were completed:

1. Four Python scripts for profiling, cleaning, validation and reporting.
2. Eight cleaned CSV datasets.
3. Rejected duplicate records.
4. Customer and product validation reports.
5. Payment and delivery validation reports.
6. Consolidated Excel data-quality report.
7. GitHub contribution through the `member2-python-cleaning` branch and pull request.

## 9. Learning Outcomes

- Improved practical knowledge of Python and Pandas.
- Learned real-world data cleaning and transformation techniques.
- Understood data validation and referential integrity.
- Gained experience handling missing and duplicate records.
- Learned payment reconciliation and data-quality reporting.
- Improved Git, GitHub and team collaboration skills.

## 10. Conclusion

Through this task, I contributed to improving the quality and reliability of the e-commerce datasets.

The cleaned datasets, rejected records, validation results and quality reports provide a structured foundation for the next stages of database development and business analysis.

**Role:** Member 2 – Python Developer  
**Project:** E-Commerce Data Integration Challenge
