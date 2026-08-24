from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_required
from app import db
from app.models.product import Product, Category
from app.models.stock import Warehouse, Stock
from app.products.forms import ProductForm, CategoryForm
from decimal import Decimal
import random

products_bp = Blueprint('products', __name__)

@products_bp.route('/')
@login_required
def list_products():
    products = Product.query.order_by(Product.created_at.desc()).all()
    return render_template('products/list.html', products=products)

@products_bp.route('/add', methods=['GET', 'POST'])
@login_required
def add_product():
    form = ProductForm()
    
    categories = Category.query.all()
    form.category_id.choices = [(c.id, c.name) for c in categories]
    
    if request.method == 'GET' and not form.sku.data:
        form.sku.data = f"SKU-{random.randint(10000, 99999)}"

    if form.validate_on_submit():
        existing_sku = Product.query.filter_by(sku=form.sku.data).first()
        if existing_sku:
            flash(f"SKU '{form.sku.data}' already exists. Use a unique SKU.", "danger")
            return render_template('products/form.html', form=form, title="Add New Product")

        product = Product(
            name=form.name.data,
            sku=form.sku.data,
            barcode=form.barcode.data or None,
            category_id=form.category_id.data,
            hsn_code=form.hsn_code.data or None,
            unit=form.unit.data,
            purchase_price=form.purchase_price.data,
            wholesale_price=form.wholesale_price.data,
            retail_price=form.retail_price.data,
            mrp=form.mrp.data,
            gst_rate=Decimal(form.gst_rate.data),
            min_stock_level=form.min_stock_level.data,
            reorder_quantity=form.reorder_quantity.data,
            is_active=form.is_active.data
        )
        db.session.add(product)
        db.session.flush()

        main_wh = Warehouse.query.filter_by(code='WH-MAIN').first()
        if main_wh:
            stock = Stock(product_id=product.id, warehouse_id=main_wh.id, quantity=Decimal('0.0'))
            db.session.add(stock)

        db.session.commit()
        flash(f"Product '{product.name}' added successfully!", "success")
        return redirect(url_for('products.list_products'))

    return render_template('products/form.html', form=form, title="Add New Product")

@products_bp.route('/edit/<int:id>', methods=['GET', 'POST'])
@login_required
def edit_product(id):
    product = db.session.get(Product, id)
    if not product:
        flash("Product not found.", "danger")
        return redirect(url_for('products.list_products'))

    form = ProductForm(obj=product)
    categories = Category.query.all()
    form.category_id.choices = [(c.id, c.name) for c in categories]
    form.gst_rate.data = str(int(product.gst_rate))

    if form.validate_on_submit():
        product.name = form.name.data
        product.sku = form.sku.data
        product.barcode = form.barcode.data or None
        product.category_id = form.category_id.data
        product.hsn_code = form.hsn_code.data or None
        product.unit = form.unit.data
        product.purchase_price = form.purchase_price.data
        product.wholesale_price = form.wholesale_price.data
        product.retail_price = form.retail_price.data
        product.mrp = form.mrp.data
        product.gst_rate = Decimal(form.gst_rate.data)
        product.min_stock_level = form.min_stock_level.data
        product.reorder_quantity = form.reorder_quantity.data
        product.is_active = form.is_active.data

        db.session.commit()
        flash(f"Product '{product.name}' updated successfully!", "success")
        return redirect(url_for('products.list_products'))

    return render_template('products/form.html', form=form, title="Edit Product")

@products_bp.route('/categories', methods=['GET', 'POST'])
@login_required
def categories():
    form = CategoryForm()
    all_categories = Category.query.all()
    form.parent_id.choices = [(0, '-- None (Top Level) --')] + [(c.id, c.name) for c in all_categories]

    if form.validate_on_submit():
        parent_val = form.parent_id.data if form.parent_id.data != 0 else None
        category = Category(name=form.name.data, parent_id=parent_val)
        db.session.add(category)
        db.session.commit()
        flash(f"Category '{category.name}' created successfully!", "success")
        return redirect(url_for('products.categories'))

    return render_template('products/categories.html', categories=all_categories, form=form)

import io
import barcode
from barcode.writer import ImageWriter
import qrcode
from flask import send_file

@products_bp.route('/<int:id>/barcode')
@login_required
def generate_barcode(id):
    product = db.session.get(Product, id)
    if not product:
        flash("Product not found.", "danger")
        return redirect(url_for('products.list_products'))

    # Generate standard Code128 barcode image
    code128 = barcode.get_barcode_class('code128')
    barcode_instance = code128(product.sku, writer=ImageWriter())
    
    buffer = io.BytesIO()
    barcode_instance.write(buffer, options={"write_text": True, "font_size": 10, "text_distance": 4.0})
    buffer.seek(0)
    
    return send_file(buffer, mimetype='image/png')

@products_bp.route('/<int:id>/qrcode')
@login_required
def generate_qrcode(id):
    product = db.session.get(Product, id)
    if not product:
        flash("Product not found.", "danger")
        return redirect(url_for('products.list_products'))

    qr = qrcode.QRCode(version=1, box_size=6, border=2)
    payload = f"SKU:{product.sku}|NAME:{product.name}|PRICE:{product.retail_price}"
    qr.add_data(payload)
    qr.make(fit=True)
    img = qr.make_image(fill_color="black", back_color="white")

    buffer = io.BytesIO()
    img.save(buffer, 'PNG')
    buffer.seek(0)

    return send_file(buffer, mimetype='image/png')

@products_bp.route('/<int:id>/labels')
@login_required
def print_labels(id):
    product = db.session.get(Product, id)
    if not product:
        flash("Product not found.", "danger")
        return redirect(url_for('products.list_products'))
    return render_template('products/labels.html', product=product)