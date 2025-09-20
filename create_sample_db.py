from app import app
from models import db, User, Sale
from werkzeug.security import generate_password_hash
from datetime import datetime
import random

with app.app_context():
    db.drop_all()
    db.create_all()

    # Add sample users
    admin = User(username="admin", password=generate_password_hash("admin123"), role="admin")
    user = User(username="user", password=generate_password_hash("user123"), role="user")
    db.session.add(admin)
    db.session.add(user)

    # Product options
    products = ["Mobile", "Laptop", "TV", "Fridge", "Washing Machine"]

    # Generate fake sales data
    for month in range(12):
        sale_date = datetime(2024, month + 1, 15)
        product = random.choice(products)
        gross = random.randint(50000, 120000)
        discount = random.randint(2000, 8000)
        rebate = random.randint(1000, 5000)
        cash_discount = random.randint(1000, 4000)
        net = gross - (discount + rebate + cash_discount)

        sale = Sale(
            date=sale_date,
            product_name=product,
            gross_sale=gross,
            discount=discount,
            rebate=rebate,
            cash_discount=cash_discount,
            net_sale=net
        )
        db.session.add(sale)

    db.session.commit()
    print("Sample database created successfully.")
