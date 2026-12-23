"""
Member 1 - Data Integration Engineer (Tanya)
Script: generate_source_data.py
Purpose:
    Generates the six ShopSphere source datasets in data/raw/ and the
    product identifier mapping table in data/mapping/product_id_mapping.csv,
    matching the schema and data-quality complications specified in
    Day_03_Ecommerce_Data_Integration_Hackathon.pdf.
"""

import csv
import random
from datetime import datetime, timedelta
from pathlib import Path

SEED = 42
BASE_DIR = Path(__file__).resolve().parents[2]
RAW_DIR = BASE_DIR / "data" / "raw"
MAPPING_DIR = BASE_DIR / "data" / "mapping"


def format_date_varied(dt: datetime, fmt_choice: int) -> str:
    """Format a datetime using varied source-system date formats."""
    formats = [
        "%Y-%m-%d",
        "%d/%m/%Y",
        "%d-%m-%Y",
        "%m/%d/%Y",
    ]
    return dt.strftime(formats[fmt_choice % len(formats)])


def format_mobile_varied(ten_digit: str, fmt_choice: int) -> str:
    """Format a 10-digit mobile number in inconsistent ways."""
    if fmt_choice % 5 == 0:
        return f"+91-{ten_digit}"
    if fmt_choice % 5 == 1:
        return f"+91 {ten_digit}"
    if fmt_choice % 5 == 2:
        return f"0{ten_digit}"
    if fmt_choice % 5 == 3:
        return f"91{ten_digit}"
    return ten_digit


def main() -> None:
    random.seed(SEED)
    RAW_DIR.mkdir(parents=True, exist_ok=True)
    MAPPING_DIR.mkdir(parents=True, exist_ok=True)

    # 1. Product Master (20 products: PROD101 .. PROD120)
    #    Mapped to Mobile item_code: ITEM501 .. ITEM520
    products_spec = [
        ("PROD101", "ITEM501", "Wireless Bluetooth Headphones", "Electronics", "SoundCore", 2499.00, 15),
        ("PROD102", "ITEM502", "Smart Fitness Watch", "Electronics", "FitPulse", 4999.00, 8),
        ("PROD103", "ITEM503", "Mechanical Gaming Keyboard", "Electronics", "KeyForge", 3499.00, 42),
        ("PROD104", "ITEM504", "USB-C Fast Charger 65W", "Electronics", "VoltMax", 1299.00, 120),
        ("PROD105", "ITEM505", "Cotton Crew Neck T-Shirt", "Fashion", "UrbanWear", 599.00, 10),
        ("PROD106", "ITEM506", "Slim Fit Denim Jeans", "Fashion", "DenimCo", 1899.00, 65),
        ("PROD107", "ITEM507", "Running Sports Shoes", "Footwear", "StridePro", 3299.00, 12),
        ("PROD108", "ITEM508", "Leather Casual Loafers", "Footwear", "WalkCraft", 2799.00, 35),
        ("PROD109", "ITEM509", "Stainless Steel Water Bottle", "Home & Kitchen", "HydroPure", 799.00, 90),
        ("PROD110", "ITEM510", "Non-Stick Cookware Set", "Home & Kitchen", "ChefMate", 3999.00, 22),
        ("PROD111", "ITEM511", "Electric Kettle 1.5L", "Home & Kitchen", "BrewEase", 1499.00, 5),
        ("PROD112", "ITEM512", "Ergonomic Laptop Stand", "Accessories", "DeskLift", 1199.00, 55),
        ("PROD113", "ITEM513", "Waterproof Laptop Backpack", "Accessories", "PackSmart", 2199.00, 40),
        ("PROD114", "ITEM514", "Polarized Sunglasses", "Accessories", "SunShade", 999.00, 75),
        ("PROD115", "ITEM515", "Organic Green Tea 250g", "Grocery", "LeafPure", 449.00, 110),
        ("PROD116", "ITEM516", "Cold Pressed Olive Oil 1L", "Grocery", "MedHarvest", 1099.00, 30),
        ("PROD117", "ITEM517", "Vitamin C Face Serum", "Beauty", "GlowLab", 699.00, 14),
        ("PROD118", "ITEM518", "Matte Liquid Lipstick", "Beauty", "ColorVibe", 499.00, 85),
        ("PROD119", "ITEM519", "Yoga Mat Anti-Slip 6mm", "Sports", "ZenFlex", 1399.00, 18),
        ("PROD120", "ITEM520", "Adjustable Dumbbell Set", "Sports", "IronCore", 5499.00, 7),
    ]

    with open(RAW_DIR / "product_master.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["product_id", "product_name", "category", "brand", "unit_price", "stock_quantity"])
        for prod_id, _, name, cat, brand, price, stock in products_spec:
            writer.writerow([prod_id, name, cat, brand, f"{price:.2f}", stock])

    with open(MAPPING_DIR / "product_id_mapping.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["product_id", "item_code", "product_name", "mapping_source"])
        for prod_id, item_code, name, *_ in products_spec:
            writer.writerow([prod_id, item_code, name, "ShopSphere Catalog Crosswalk"])

    # 2. Customer Master (55 unique customers + 5 duplicate rows = 60 rows)
    first_names = [
        "Aarav", "Ananya", "Rohan", "Priya", "Vikram", "Sneha", "Karan", "Neha",
        "Aditya", "Pooja", "Rahul", "Divya", "Siddharth", "Kavya", "Arjun",
        "Meera", "Nikhil", "Riya", "Varun", "Isha", "Manish", "Shreya",
    ]
    last_names = [
        "Sharma", "Verma", "Patel", "Reddy", "Nair", "Iyer", "Gupta", "Mehta",
        "Joshi", "Kulkarni", "Singh", "Rao", "Das", "Chopra", "Malhotra",
    ]
    cities = ["Bengaluru", "Mumbai", "Delhi", "Hyderabad", "Chennai", "Pune", "Kolkata", "Ahmedabad"]

    customers = []
    base_reg = datetime(2025, 1, 5)
    for i in range(1, 56):
        cust_id = f"CUST{i:03d}"
        fname = first_names[(i * 3) % len(first_names)]
        lname = last_names[(i * 5) % len(last_names)]
        name = f"{fname} {lname}"
        email = f"{fname.lower()}.{lname.lower()}{i}@example.com" if i != 19 else ""
        mobile_10 = f"98{76500000 + i * 137}"
        mobile_raw = format_mobile_varied(mobile_10, i)
        city = cities[i % len(cities)] if i != 33 else ""
        reg_date = format_date_varied(base_reg + timedelta(days=i * 6), i)
        customers.append({
            "customer_id": cust_id,
            "customer_name": name,
            "email": email,
            "mobile_number": mobile_raw,
            "mobile_10": mobile_10,
            "city": city,
            "registration_date": reg_date,
        })

    with open(RAW_DIR / "customer_master.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["customer_id", "customer_name", "email", "mobile_number", "city", "registration_date"])
        for c in customers:
            writer.writerow([
                c["customer_id"], c["customer_name"], c["email"],
                c["mobile_number"], c["city"], c["registration_date"],
            ])
        # Add 5 duplicate customer rows with different formatting/IDs
        for dup_idx, orig_idx in enumerate([2, 7, 14, 25, 40], start=56):
            orig = customers[orig_idx]
            writer.writerow([
                f"CUST{dup_idx:03d}",
                orig["customer_name"],
                orig["email"],
                format_mobile_varied(orig["mobile_10"], dup_idx + 2),
                orig["city"],
                orig["registration_date"],
            ])

    # 3. Website Orders (115 unique + 5 duplicate rows = 120 rows)
    #    Columns: website_order_id, customer_id, product_id, order_date, quantity, unit_price, order_status
    prod_lookup = {p[0]: p for p in products_spec}
    item_lookup = {p[1]: p for p in products_spec}
    order_statuses = ["Confirmed", "Shipped", "Delivered", "Cancelled", "Returned"]

    start_date = datetime(2026, 7, 1)
    website_rows = []
    unified_expected = []  # track for payment/delivery generation

    for idx in range(1, 116):
        web_oid = f"WEB{1000 + idx}"
        cust = customers[(idx * 7) % 50]  # first 50 customers appear on website
        cust_id = cust["customer_id"] if idx not in (28, 74) else ""  # missing customer ref
        prod = products_spec[(idx * 3) % len(products_spec)]
        prod_id = prod[0] if idx != 63 else "PROD999"  # invalid product ref
        dt = start_date + timedelta(days=random.randint(0, 150))
        order_date = format_date_varied(dt, idx)
        qty = random.randint(1, 4)
        unit_price = prod[5]
        # Introduce dirty price string on a couple of rows for Member 2
        price_str = f"₹{unit_price:,.2f}" if idx in (12, 48) else f"{unit_price:.2f}"
        qty_str = str(-1) if idx == 88 else str(qty)
        status = random.choices(order_statuses, weights=[15, 20, 45, 12, 8], k=1)[0]
        if idx == 10:
            status = "Cancelled"  # Test Case 06: cancelled order with successful payment
        if idx == 15:
            status = "Delivered"  # Test Case 04: payment mismatch
            unit_price = 2500.00
            price_str = "2500.00"
            qty_str = "2"
            qty = 2

        row = [web_oid, cust_id, prod_id, order_date, qty_str, price_str, status]
        website_rows.append(row)
        unified_expected.append({
            "source_order_id": web_oid,
            "source_system": "Website",
            "expected_amount": max(qty, 1) * unit_price,
            "dt": dt,
            "status": status,
            "special": idx,
        })

    # Add 5 duplicate website order rows
    for dup_i in [4, 19, 37, 52, 91]:
        website_rows.append(list(website_rows[dup_i]))

    with open(RAW_DIR / "website_orders.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["website_order_id", "customer_id", "product_id", "order_date", "quantity", "unit_price", "order_status"])
        writer.writerows(website_rows)

    # 4. Mobile Application Orders (95 unique + 5 duplicate rows = 100 rows)
    #    Columns: mobile_order_id, customer_mobile, item_code, purchase_date, item_quantity, selling_price, status
    mobile_rows = []
    for idx in range(1, 96):
        mob_oid = f"MOB{2000 + idx}"
        # Overlap with website customers (indices 0..34) + mobile-only customers (50..54)
        if idx in (22, 67):
            mob_str = ""  # missing mobile
        elif idx == 44:
            mob_str = "9999900000"  # unknown customer
        else:
            cust = customers[(idx * 5) % 55]
            mob_str = format_mobile_varied(cust["mobile_10"], idx + 1)

        prod = products_spec[(idx * 4) % len(products_spec)]
        item_code = prod[1] if idx != 58 else "ITEM999"  # invalid/unmapped item_code
        dt = start_date + timedelta(days=random.randint(0, 150))
        purchase_date = format_date_varied(dt, idx + 2)
        qty = random.randint(1, 3)
        selling_price = prod[5]
        price_str = f"₹{selling_price:,.0f}" if idx in (17, 71) else f"{selling_price:.2f}"
        status = random.choices(order_statuses, weights=[15, 20, 45, 12, 8], k=1)[0]
        if idx == 30:
            status = "Cancelled"  # cancelled order with successful payment

        row = [mob_oid, mob_str, item_code, purchase_date, str(qty), price_str, status]
        mobile_rows.append(row)
        unified_expected.append({
            "source_order_id": mob_oid,
            "source_system": "Mobile",
            "expected_amount": qty * selling_price,
            "dt": dt,
            "status": status,
            "special": 1000 + idx,
        })

    # Add 5 duplicate mobile order rows
    for dup_i in [3, 18, 41, 60, 82]:
        mobile_rows.append(list(mobile_rows[dup_i]))

    with open(RAW_DIR / "mobile_orders.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["mobile_order_id", "customer_mobile", "item_code", "purchase_date", "item_quantity", "selling_price", "status"])
        writer.writerows(mobile_rows)

    # 5. Payment Transactions
    #    Columns: payment_id, order_reference, payment_date, payment_method, payment_amount, payment_status
    payment_methods = ["UPI", "Credit Card", "Debit Card", "Net Banking", "Cash on Delivery"]
    payment_rows = []
    pay_counter = 1

    for idx, order in enumerate(unified_expected):
        # Skip payment for ~7% of orders (missing payment records)
        if idx % 15 == 11:
            continue

        pay_id = f"PAY{3000 + pay_counter}"
        pay_counter += 1
        pay_dt = format_date_varied(order["dt"] + timedelta(days=random.randint(0, 2)), idx)
        method = random.choice(payment_methods)
        amount = order["expected_amount"]
        pay_status = "Success"

        if order["special"] == 15:
            # Test Case 04: Order amount 5000, payment 4500
            amount = 4500.00
        elif idx % 17 == 0 and order["status"] != "Cancelled":
            # Random payment amount mismatch
            amount = round(amount * 0.9, 2)

        if order["status"] == "Cancelled" and order["special"] not in (10, 1030):
            pay_status = random.choice(["Refunded", "Failed"])
        elif idx % 14 == 0 and order["special"] not in (10, 1030):
            pay_status = "Failed"
        elif method == "Cash on Delivery" and order["status"] in ("Confirmed", "Shipped"):
            pay_status = "Pending"

        payment_rows.append([pay_id, order["source_order_id"], pay_dt, method, f"{amount:.2f}", pay_status])

    # Add 4 orphan payments (payments without matching orders)
    for orphan_i in range(1, 5):
        pay_id = f"PAY{3000 + pay_counter}"
        pay_counter += 1
        payment_rows.append([
            pay_id,
            f"WEB999{orphan_i}",
            format_date_varied(start_date + timedelta(days=orphan_i * 10), orphan_i),
            "UPI",
            "1599.00",
            "Success",
        ])

    with open(RAW_DIR / "payment_transactions.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["payment_id", "order_reference", "payment_date", "payment_method", "payment_amount", "payment_status"])
        writer.writerows(payment_rows)

    # 6. Delivery Information
    #    Columns: delivery_id, order_reference, courier_partner, dispatch_date, delivery_date, delivery_status
    couriers = ["BlueDart", "Delhivery", "DTDC", "Ecom Express", "Xpressbees"]
    delivery_rows = []
    del_counter = 1

    for idx, order in enumerate(unified_expected):
        # Skip delivery for ~10% of orders (missing delivery records, including Test Case 05)
        if idx % 10 == 4:
            continue

        del_id = f"DEL{4000 + del_counter}"
        del_counter += 1
        courier = random.choice(couriers)
        disp_dt = order["dt"] + timedelta(days=1)
        disp_str = format_date_varied(disp_dt, idx)

        if order["status"] == "Delivered":
            del_status = "Delivered"
            del_str = format_date_varied(disp_dt + timedelta(days=random.randint(2, 5)), idx + 1)
        elif order["status"] == "Cancelled":
            # Include 2 cases where order is Cancelled but delivery is marked Delivered
            if order["special"] in (10, 1030):
                del_status = "Delivered"
                del_str = format_date_varied(disp_dt + timedelta(days=3), idx)
            else:
                del_status = "Cancelled"
                del_str = ""
        elif order["status"] == "Returned":
            del_status = "Returned"
            del_str = format_date_varied(disp_dt + timedelta(days=4), idx)
        elif order["status"] == "Shipped":
            del_status = "In Transit"
            del_str = ""
        else:
            del_status = "Pending"
            del_str = ""

        delivery_rows.append([del_id, order["source_order_id"], courier, disp_str, del_str, del_status])

    with open(RAW_DIR / "delivery_information.csv", "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["delivery_id", "order_reference", "courier_partner", "dispatch_date", "delivery_date", "delivery_status"])
        writer.writerows(delivery_rows)

    print("Successfully generated 6 source datasets in:", RAW_DIR)
    print("Successfully generated product mapping table in:", MAPPING_DIR / "product_id_mapping.csv")


if __name__ == "__main__":
    main()
