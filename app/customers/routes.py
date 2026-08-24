from flask import Blueprint, render_template, request, redirect, url_for, flash
from flask_login import login_required
from decimal import Decimal
from app import db
from app.models.customer import Customer, CustomerPayment
from app.models.sale import Sale

customers_bp = Blueprint('customers', __name__)

@customers_bp.route('/')
@login_required
def list_customers():
    customers = Customer.query.order_by(Customer.current_balance.desc()).all()
    return render_template('customers/list.html', customers=customers)

@customers_bp.route('/add', methods=['POST'])
@login_required
def add_customer():
    name = request.form.get('name')
    phone = request.form.get('phone')
    email = request.form.get('email')
    address = request.form.get('address')
    credit_limit = Decimal(request.form.get('credit_limit') or '0.0')

    if not name or not phone:
        flash("Name and Phone Number are required.", "danger")
        return redirect(url_for('customers.list_customers'))

    existing = Customer.query.filter_by(phone=phone).first()
    if existing:
        flash("A customer with this phone number already exists.", "danger")
        return redirect(url_for('customers.list_customers'))

    customer = Customer(
        name=name,
        phone=phone,
        email=email,
        address=address,
        credit_limit=credit_limit,
        current_balance=Decimal('0.0')
    )
    db.session.add(customer)
    db.session.commit()
    flash(f"Customer '{name}' added successfully!", "success")
    return redirect(url_for('customers.list_customers'))

@customers_bp.route('/<int:id>/ledger')
@login_required
def ledger(id):
    customer = db.session.get(Customer, id)
    if not customer:
        flash("Customer not found.", "danger")
        return redirect(url_for('customers.list_customers'))

    # Retrieve sales and payments for customer
    sales = Sale.query.filter_by(customer_phone=customer.phone).all()
    payments = CustomerPayment.query.filter_by(customer_id=customer.id).order_by(CustomerPayment.created_at.desc()).all()

    return render_template('customers/ledger.html', customer=customer, sales=sales, payments=payments)

@customers_bp.route('/<int:id>/pay', methods=['POST'])
@login_required
def collect_payment(id):
    customer = db.session.get(Customer, id)
    if not customer:
        flash("Customer not found.", "danger")
        return redirect(url_for('customers.list_customers'))

    amount = Decimal(request.form.get('amount') or '0.0')
    payment_mode = request.form.get('payment_mode') or 'CASH'
    note = request.form.get('note') or 'Account repayment'

    if amount <= 0:
        flash("Payment amount must be greater than zero.", "danger")
        return redirect(url_for('customers.ledger', id=customer.id))

    customer.current_balance = max(Decimal('0.0'), customer.current_balance - amount)
    payment = CustomerPayment(
        customer_id=customer.id,
        amount=amount,
        payment_mode=payment_mode,
        note=note
    )
    db.session.add(payment)
    db.session.commit()

    flash(f"Payment of ₹{amount} recorded for {customer.name}.", "success")
    return redirect(url_for('customers.ledger', id=customer.id))