from datetime import datetime
from app import db

class Customer(db.Model):
    __tablename__ = 'customers'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(150), nullable=False)
    phone = db.Column(db.String(20), unique=True, nullable=False, index=True)
    email = db.Column(db.String(120), nullable=True)
    address = db.Column(db.Text, nullable=True)
    credit_limit = db.Column(db.Numeric(10, 2), default=0.0)
    current_balance = db.Column(db.Numeric(10, 2), default=0.0)  # Amount owed (Udhar)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

    payments = db.relationship('CustomerPayment', backref='customer', cascade='all, delete-orphan', lazy=True)

class CustomerPayment(db.Model):
    __tablename__ = 'customer_payments'
    id = db.Column(db.Integer, primary_key=True)
    customer_id = db.Column(db.Integer, db.ForeignKey('customers.id'), nullable=False)
    amount = db.Column(db.Numeric(10, 2), nullable=False)
    payment_mode = db.Column(db.String(30), default='CASH')  # CASH, UPI, BANK
    note = db.Column(db.String(200), nullable=True)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)