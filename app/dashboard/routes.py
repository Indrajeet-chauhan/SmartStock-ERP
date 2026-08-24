from flask import Blueprint, render_template
from flask_login import login_required, current_user
from sqlalchemy import func
from datetime import datetime, date
from decimal import Decimal
from app import db
from app.models.product import Product
from app.models.stock import Stock
from app.models.sale import Sale, SaleItem
from app.models.purchase import PurchaseOrder, Supplier

dashboard_bp = Blueprint('dashboard', __name__)

@dashboard_bp.route('/')
@login_required
def index():
    today_start = datetime.combine(date.today(), datetime.min.time())
    
    # 1. Total active products
    total_products = Product.query.filter_by(is_active=True).count()
    
    # 2. Low stock count
    low_stock_count = Product.query.join(Stock).filter(Stock.quantity <= Product.min_stock_level).count()
    
    # 3. Today's sales total
    today_sales_sum = db.session.query(func.coalesce(func.sum(Sale.grand_total), 0.0))\
        .filter(Sale.created_at >= today_start).scalar()
    
    # 4. Today's estimated net margin / profit (Sale price - Purchase cost)
    today_sale_items = db.session.query(SaleItem, Product)\
        .join(Sale, SaleItem.sale_id == Sale.id)\
        .join(Product, SaleItem.product_id == Product.id)\
        .filter(Sale.created_at >= today_start).all()
        
    today_profit = Decimal('0.0')
    for item, product in today_sale_items:
        margin_per_unit = item.unit_price - product.purchase_price
        today_profit += margin_per_unit * item.quantity

    # 5. Recent sales & purchase orders for feed
    recent_sales = Sale.query.order_by(Sale.created_at.desc()).limit(5).all()
    recent_purchases = PurchaseOrder.query.order_by(PurchaseOrder.created_at.desc()).limit(5).all()

    metrics = {
        'total_products': total_products,
        'low_stock_count': low_stock_count,
        'today_sales': float(today_sales_sum),
        'today_profit': float(today_profit),
        'total_suppliers': Supplier.query.count()
    }

    return render_template(
        'dashboard/index.html',
        metrics=metrics,
        recent_sales=recent_sales,
        recent_purchases=recent_purchases,
        user=current_user
    )