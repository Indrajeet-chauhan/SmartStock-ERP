from flask import Blueprint, render_template, request, redirect, url_for, flash, jsonify
from flask_login import login_required
from decimal import Decimal
from datetime import datetime
import random
from app import db
from app.models.product import Product
from app.models.stock import Warehouse, Stock, StockMovement
from app.models.sale import Sale, SaleItem
from flask import jsonify
sales_bp = Blueprint('sales', __name__)

@sales_bp.route('/')
@login_required
def list_sales():
    sales = Sale.query.order_by(Sale.created_at.desc()).all()
    return render_template('sales/list.html', sales=sales)

@sales_bp.route('/pos', methods=['GET', 'POST'])
@login_required
def pos():
    if request.method == 'POST':
        data = request.get_json()
        if not data or not data.get('items'):
            return jsonify({'success': False, 'message': 'Cart is empty!'}), 400

        customer_name = data.get('customer_name') or 'Walk-in Customer'
        customer_phone = data.get('customer_phone') or ''
        payment_mode = data.get('payment_mode') or 'CASH'
        discount = Decimal(str(data.get('discount', 0)))

        invoice_no = f"INV-{datetime.utcnow().strftime('%y%m%d')}-{random.randint(1000, 9999)}"
        main_wh = Warehouse.query.filter_by(code='WH-MAIN').first()

        subtotal = Decimal('0.0')
        total_gst = Decimal('0.0')

        sale = Sale(
            invoice_no=invoice_no,
            customer_name=customer_name,
            customer_phone=customer_phone,
            payment_mode=payment_mode,
            discount=discount
        )
        db.session.add(sale)
        db.session.flush()

        for item in data['items']:
            prod_id = int(item['product_id'])
            qty = Decimal(str(item['quantity']))
            price = Decimal(str(item['unit_price']))

            product = db.session.get(Product, prod_id)
            if not product:
                continue

            # Check stock
            stock = Stock.query.filter_by(product_id=prod_id, warehouse_id=main_wh.id).first()
            if not stock or stock.quantity < qty:
                db.session.rollback()
                return jsonify({'success': False, 'message': f"Insufficient stock for {product.name}!"}), 400

            # Deduct stock
            stock.quantity -= qty

            # Item calculation
            line_subtotal = qty * price
            line_gst = (line_subtotal * product.gst_rate) / Decimal('100.0')
            line_total = line_subtotal + line_gst

            subtotal += line_subtotal
            total_gst += line_gst

            sale_item = SaleItem(
                sale_id=sale.id,
                product_id=prod_id,
                quantity=qty,
                unit_price=price,
                gst_rate=product.gst_rate,
                gst_amount=line_gst,
                total=line_total
            )
            db.session.add(sale_item)

            # Record inventory movement audit
            movement = StockMovement(
                product_id=prod_id,
                warehouse_id=main_wh.id,
                movement_type="SALE-POS",
                reference_id=invoice_no,
                qty_in=Decimal('0.0'),
                qty_out=qty,
                balance_qty=stock.quantity,
                unit_rate=product.purchase_price
            )
            db.session.add(movement)

        sale.subtotal = subtotal
        sale.gst_amount = total_gst
        sale.grand_total = (subtotal + total_gst) - discount

        db.session.commit()
        return jsonify({'success': True, 'invoice_id': sale.id, 'invoice_no': sale.invoice_no})

    products = Product.query.filter_by(is_active=True).all()
    return render_template('sales/pos.html', products=products)

@sales_bp.route('/invoice/<int:id>')
@login_required
def invoice(id):
    sale = db.session.get(Sale, id)
    if not sale:
        flash("Invoice not found.", "danger")
        return redirect(url_for('sales.list_sales'))
    return render_template('sales/invoice.html', sale=sale)





@sales_bp.route('/api/product-by-barcode/<barcode>')
@login_required
def get_product_by_barcode(barcode):
    # Find product by SKU or barcode
    product = Product.query.filter((Product.sku == barcode) | (Product.name.ilike(f"%{barcode}%"))).first()
    if not product:
        return jsonify({'success': False, 'message': 'Product not found'}), 404
    
    # Get available stock
    stock = Stock.query.filter_by(product_id=product.id).first()
    available_qty = float(stock.quantity) if stock else 0.0

    return jsonify({
        'success': True,
        'id': product.id,
        'name': product.name,
        'sku': product.sku,
        'retail_price': float(product.retail_price),
        'gst_rate': float(product.gst_rate),
        'available_qty': available_qty
    })