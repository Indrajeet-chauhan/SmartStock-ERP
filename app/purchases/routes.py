from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required
from decimal import Decimal
from datetime import datetime
import random
from app import db
from app.models.product import Product
from app.models.stock import Warehouse, Stock, StockMovement
from app.models.purchase import Supplier, PurchaseOrder, PurchaseItem

purchases_bp = Blueprint('purchases', __name__)

@purchases_bp.route('/')
@login_required
def list_purchases():
    purchases = PurchaseOrder.query.order_by(PurchaseOrder.created_at.desc()).all()
    return render_template('purchases/list.html', purchases=purchases)

@purchases_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add_purchase():
    suppliers = Supplier.query.all()
    products = Product.query.filter_by(is_active=True).all()

    if request.method == 'POST':
        supplier_id = request.form.get('supplier_id')
        product_ids = request.form.getlist('product_id[]')
        quantities = request.form.getlist('quantity[]')
        costs = request.form.getlist('unit_cost[]')

        if not supplier_id or not product_ids:
            flash("Please select a supplier and at least one product.", "danger")
            return redirect(url_for('purchases.add_purchase'))

        po_number = f"PO-{datetime.utcnow().strftime('%y%m%d')}-{random.randint(1000, 9999)}"
        main_wh = Warehouse.query.filter_by(code='WH-MAIN').first()

        subtotal = Decimal('0.0')
        total_gst = Decimal('0.0')

        po = PurchaseOrder(po_number=po_number, supplier_id=int(supplier_id), status='Received')
        db.session.add(po)
        db.session.flush()

        for i in range(len(product_ids)):
            prod_id = int(product_ids[i])
            qty = Decimal(str(quantities[i]))
            cost = Decimal(str(costs[i]))

            product = db.session.get(Product, prod_id)
            if not product:
                continue

            # Update purchase price on product master
            product.purchase_price = cost

            # Increase warehouse stock
            stock = Stock.query.filter_by(product_id=prod_id, warehouse_id=main_wh.id).first()
            if not stock:
                stock = Stock(product_id=prod_id, warehouse_id=main_wh.id, quantity=Decimal('0.0'))
                db.session.add(stock)

            stock.quantity += qty

            line_sub = qty * cost
            line_gst = (line_sub * product.gst_rate) / Decimal('100.0')
            line_tot = line_sub + line_gst

            subtotal += line_sub
            total_gst += line_gst

            pi = PurchaseItem(
                purchase_order_id=po.id,
                product_id=prod_id,
                quantity=qty,
                unit_cost=cost,
                gst_rate=product.gst_rate,
                gst_amount=line_gst,
                total=line_tot
            )
            db.session.add(pi)

            # Record inventory audit log
            movement = StockMovement(
                product_id=prod_id,
                warehouse_id=main_wh.id,
                movement_type="PURCHASE-IN",
                reference_id=po_number,
                qty_in=qty,
                qty_out=Decimal('0.0'),
                balance_qty=stock.quantity,
                unit_rate=cost
            )
            db.session.add(movement)

        po.subtotal = subtotal
        po.gst_amount = total_gst
        po.grand_total = subtotal + total_gst

        db.session.commit()
        flash(f"Purchase Order '{po_number}' recorded and stock updated successfully!", "success")
        return redirect(url_for('purchases.list_purchases'))

    return render_template('purchases/form.html', suppliers=suppliers, products=products)

@purchases_bp.route('/suppliers', methods=['GET', 'POST'])
@login_required
def suppliers():
    if request.method == 'POST':
        name = request.form.get('name')
        contact_person = request.form.get('contact_person')
        phone = request.form.get('phone')
        email = request.form.get('email')
        address = request.form.get('address')

        if name:
            sup = Supplier(name=name, contact_person=contact_person, phone=phone, email=email, address=address)
            db.session.add(sup)
            db.session.commit()
            flash(f"Supplier '{name}' added successfully!", "success")
        return redirect(url_for('purchases.suppliers'))

    suppliers_list = Supplier.query.all()
    return render_template('purchases/suppliers.html', suppliers=suppliers_list)