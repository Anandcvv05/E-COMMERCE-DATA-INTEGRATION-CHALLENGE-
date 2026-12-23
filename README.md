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
