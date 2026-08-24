from datetime import datetime
from app import db

class Warehouse(db.Model):
    __tablename__ = 'warehouses'
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    code = db.Column(db.String(20), unique=True, nullable=False)
    location = db.Column(db.String(200), nullable=True)

class Stock(db.Model):
    __tablename__ = 'stock'
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    warehouse_id = db.Column(db.Integer, db.ForeignKey('warehouses.id'), nullable=False)
    quantity = db.Column(db.Numeric(12, 2), default=0.0, nullable=False)

    __table_args__ = (db.UniqueConstraint('product_id', 'warehouse_id', name='_product_warehouse_uc'),)

class StockMovement(db.Model):
    __tablename__ = 'stock_movements'
    id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.id'), nullable=False)
    warehouse_id = db.Column(db.Integer, db.ForeignKey('warehouses.id'), nullable=False)
    movement_type = db.Column(db.String(30), nullable=False)
    reference_id = db.Column(db.String(50), nullable=True)
    qty_in = db.Column(db.Numeric(10, 2), default=0.0)
    qty_out = db.Column(db.Numeric(10, 2), default=0.0)
    balance_qty = db.Column(db.Numeric(12, 2), nullable=False)
    unit_rate = db.Column(db.Numeric(10, 2), default=0.0)
    timestamp = db.Column(db.DateTime, default=datetime.utcnow)
