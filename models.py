from flask_sqlalchemy import SQLAlchemy

db = SQLAlchemy()

class User(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(150), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    role = db.Column(db.String(10), nullable=False)  # either 'admin' or 'user'

class Sale(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.Date, nullable=False)
    product_name = db.Column(db.String(100), nullable=False)
    gross_sale = db.Column(db.Float, nullable=False)
    discount = db.Column(db.Float, nullable=False)
    rebate = db.Column(db.Float, nullable=False)
    cash_discount = db.Column(db.Float, nullable=False)
    net_sale = db.Column(db.Float, nullable=False)
