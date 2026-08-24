from flask import Blueprint, render_template, Response, redirect, url_for, flash
from flask_login import login_required
from sqlalchemy import func
from datetime import datetime
import io
import subprocess
import pandas as pd
from app import db
from app.models.product import Product
from app.models.stock import Stock, Warehouse
from app.models.sale import Sale
from app.auth.decorators import roles_required

reports_bp = Blueprint('reports', __name__)

@reports_bp.route('/')
@login_required
@roles_required('Admin', 'Manager')
def index():
    # Inventory Valuation
    stock_items = db.session.query(Stock, Product)\
        .join(Product, Stock.product_id == Product.id).all()
    
    total_valuation = sum((s.quantity * p.purchase_price) for s, p in stock_items)
    total_items_in_stock = sum(s.quantity for s, _ in stock_items)

    # Sales & GST
    total_sales = db.session.query(func.coalesce(func.sum(Sale.grand_total), 0.0)).scalar()
    total_gst = db.session.query(func.coalesce(func.sum(Sale.gst_amount), 0.0)).scalar()

    report_data = {
        'valuation': total_valuation,
        'items_count': total_items_in_stock,
        'total_sales': float(total_sales or 0.0),
        'total_gst': float(total_gst or 0.0)
    }

    return render_template('reports/index.html', data=report_data)

@reports_bp.route('/export/stock')
@login_required
@roles_required('Admin', 'Manager')
def export_stock():
    records = db.session.query(
        Product.sku, Product.name, Product.unit, Product.purchase_price, Product.retail_price, Stock.quantity, Warehouse.name.label('warehouse')
    ).join(Stock, Product.id == Stock.product_id)\
     .join(Warehouse, Stock.warehouse_id == Warehouse.id).all()

    df = pd.DataFrame([{
        'SKU': r.sku,
        'Product Name': r.name,
        'Warehouse': r.warehouse,
        'Current Stock': float(r.quantity),
        'Unit': r.unit,
        'Purchase Price (INR)': float(r.purchase_price),
        'Retail Price (INR)': float(r.retail_price),
        'Total Valuation (INR)': float(r.quantity * r.purchase_price)
    } for r in records])

    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Stock Valuation')
    output.seek(0)

    filename = f"Stock_Report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    return Response(
        output.getvalue(),
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        headers={"Content-Disposition": f"attachment;filename={filename}"}
    )

@reports_bp.route('/export/sales')
@login_required
@roles_required('Admin', 'Manager')
def export_sales():
    sales = Sale.query.order_by(Sale.created_at.desc()).all()

    df = pd.DataFrame([{
        'Invoice No': s.invoice_no,
        'Date': s.created_at.strftime('%Y-%m-%d %H:%M'),
        'Customer': s.customer_name,
        'Phone': s.customer_phone or '',
        'Payment Mode': s.payment_mode,
        'Subtotal (INR)': float(s.subtotal),
        'GST (INR)': float(s.gst_amount),
        'Discount (INR)': float(s.discount),
        'Grand Total (INR)': float(s.grand_total)
    } for s in sales])

    output = io.BytesIO()
    with pd.ExcelWriter(output, engine='openpyxl') as writer:
        df.to_excel(writer, index=False, sheet_name='Sales GST Report')
    output.seek(0)

    filename = f"Sales_Report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    return Response(
        output.getvalue(),
        mimetype='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet',
        headers={"Content-Disposition": f"attachment;filename={filename}"}
    )

@reports_bp.route('/backup')
@login_required
@roles_required('Admin')
def trigger_backup():
    try:
        subprocess.run(['python', 'backup.py'], check=True)
        flash("System backup archive created successfully inside the /backups directory.", "success")
    except Exception as e:
        flash(f"Backup failed: {str(e)}", "danger")
    return redirect(url_for('reports.index'))