from app import app
from models import db, Sale
from datetime import datetime

# Sample sales data
sales_data = [
    ("2024-01-15", "Laptop", 102300, 5200, 1800, 3100),
    ("2024-02-15", "TV", 69000, 4700, 3000, 2900),
    ("2024-03-15", "Mobile", 113500, 6100, 4000, 3900),
    ("2024-04-15", "Fridge", 76000, 2500, 1900, 1200),
    ("2024-05-15", "Laptop", 90500, 3300, 2600, 1500),
    ("2024-06-15", "Washing Machine", 88000, 6200, 4000, 2400),
    ("2024-07-15", "TV", 99000, 3000, 2800, 1600),
    ("2024-08-15", "Mobile", 105000, 4500, 2700, 3000),
    ("2024-09-15", "Laptop", 97000, 3500, 3200, 2000),
    ("2024-10-15", "Fridge", 89000, 4000, 2100, 1800),
]

with app.app_context():
    for sale in sales_data:
        date_str, product, gross, discount, rebate, cash_discount = sale
        date = datetime.strptime(date_str, "%Y-%m-%d").date()
        net = gross - discount - rebate - cash_discount
        new_sale = Sale(
            date=date,
            product_name=product,
            gross_sale=gross,
            discount=discount,
            rebate=rebate,
            cash_discount=cash_discount,
            net_sale=net
        )
        db.session.add(new_sale)

    db.session.commit()
    print("Sample sales data inserted.")
