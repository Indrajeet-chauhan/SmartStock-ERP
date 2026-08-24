from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required
from decimal import Decimal
from flask_mail import Message
from app import db, mail
from app.models.product import Product
from app.models.stock import Warehouse, Stock, StockMovement
from app.inventory.forms import StockAdjustmentForm
from app.auth.decorators import roles_required

inventory_bp = Blueprint('inventory', __name__)

@inventory_bp.route('/')
@login_required
def stock_status():
    stocks = db.session.query(Stock, Product, Warehouse)\
        .join(Product, Stock.product_id == Product.id)\
        .join(Warehouse, Stock.warehouse_id == Warehouse.id)\
        .order_by(Product.name.asc()).all()
    
    return render_template('inventory/status.html', stocks=stocks)

@inventory_bp.route('/adjust', methods=['GET', 'POST'])
@login_required
@roles_required('Admin', 'Manager')
def adjust_stock():
    form = StockAdjustmentForm()
    
    products = Product.query.filter_by(is_active=True).all()
    warehouses = Warehouse.query.all()
    
    form.product_id.choices = [(p.id, f"{p.name} ({p.sku})") for p in products]
    form.warehouse_id.choices = [(w.id, f"{w.name} ({w.code})") for w in warehouses]

    if form.validate_on_submit():
        product_id = form.product_id.data
        warehouse_id = form.warehouse_id.data
        adj_type = form.adjustment_type.data
        qty = Decimal(str(form.quantity.data))
        reason = form.reason.data

        stock = Stock.query.filter_by(product_id=product_id, warehouse_id=warehouse_id).first()
        if not stock:
            stock = Stock(product_id=product_id, warehouse_id=warehouse_id, quantity=Decimal('0.0'))
            db.session.add(stock)

        current_qty = stock.quantity
        qty_in = Decimal('0.0')
        qty_out = Decimal('0.0')

        if adj_type == 'IN':
            new_qty = current_qty + qty
            qty_in = qty
        elif adj_type == 'OUT':
            if current_qty < qty:
                flash(f"Insufficient stock! Available: {current_qty}", "danger")
                return render_template('inventory/adjust.html', form=form)
            new_qty = current_qty - qty
            qty_out = qty
        elif adj_type == 'CORRECTION':
            if qty >= current_qty:
                qty_in = qty - current_qty
            else:
                qty_out = current_qty - qty
            new_qty = qty

        stock.quantity = new_qty

        # Record stock movement log
        movement = StockMovement(
            product_id=product_id,
            warehouse_id=warehouse_id,
            movement_type=f"ADJUSTMENT-{adj_type}",
            reference_id=reason,
            qty_in=qty_in,
            qty_out=qty_out,
            balance_qty=new_qty,
            unit_rate=Product.query.get(product_id).purchase_price
        )
        db.session.add(movement)
        db.session.commit()

        flash("Stock adjusted and recorded in inventory ledger successfully!", "success")
        return redirect(url_for('inventory.stock_status'))

    return render_template('inventory/adjust.html', form=form)

@inventory_bp.route('/movements')
@login_required
def movements_ledger():
    movements = db.session.query(StockMovement, Product, Warehouse)\
        .join(Product, StockMovement.product_id == Product.id)\
        .join(Warehouse, StockMovement.warehouse_id == Warehouse.id)\
        .order_by(StockMovement.timestamp.desc()).limit(100).all()

    return render_template('inventory/movements.html', movements=movements)

@inventory_bp.route('/alerts')
@login_required
def stock_alerts():
    low_stocks = db.session.query(Stock, Product, Warehouse)\
        .join(Product, Stock.product_id == Product.id)\
        .join(Warehouse, Stock.warehouse_id == Warehouse.id)\
        .filter(Stock.quantity <= Product.min_stock_level)\
        .order_by(Stock.quantity.asc()).all()

    return render_template('inventory/alerts.html', low_stocks=low_stocks)

@inventory_bp.route('/alerts/dispatch-email', methods=['POST'])
@login_required
def send_alert_email():
    recipient = request.form.get('recipient_email')
    if not recipient:
        flash("Recipient email is required.", "danger")
        return redirect(url_for('inventory.stock_alerts'))

    low_stocks = db.session.query(Stock, Product)\
        .join(Product, Stock.product_id == Product.id)\
        .filter(Stock.quantity <= Product.min_stock_level).all()

    if not low_stocks:
        flash("No low stock items to report at this time.", "info")
        return redirect(url_for('inventory.stock_alerts'))

    body_content = "Automated Procurement Alert - SmartStock ERP\n\nThe following items need immediate reordering:\n\n"
    for s, p in low_stocks:
        body_content += f"- {p.name} (SKU: {p.sku}): Available: {s.quantity} {p.unit} (Min Threshold: {p.min_stock_level} {p.unit}) -> Suggested Reorder: {p.reorder_quantity} {p.unit}\n"

    try:
        msg = Message(
            subject="[URGENT] Low Stock Reorder Alert - SmartStock ERP",
            recipients=[recipient],
            body=body_content
        )
        mail.send(msg)
        flash(f"Low stock procurement alert successfully emailed to {recipient}!", "success")
    except Exception as e:
        flash(f"Failed to send email: {str(e)}", "danger")

    return redirect(url_for('inventory.stock_alerts'))