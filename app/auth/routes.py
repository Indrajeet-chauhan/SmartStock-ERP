from flask import Blueprint, render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, current_user, login_required
from urllib.parse import urlsplit
from datetime import datetime
from app import db
from app.models.user import User, Role
from app.auth.forms import LoginForm, UserCreateForm
from app.auth.decorators import roles_required

auth_bp = Blueprint('auth', __name__)

@auth_bp.route('/login', methods=['GET', 'POST'])
def login():
    if current_user.is_authenticated:
        return redirect(url_for('dashboard.index'))
    
    form = LoginForm()
    if form.validate_on_submit():
        user = User.query.filter_by(username=form.username.data).first()
        if user is None or not user.check_password(form.password.data):
            flash('Invalid username or password.', 'danger')
            return redirect(url_for('auth.login'))
        
        if not user.is_active:
            flash('Your account has been deactivated. Contact Admin.', 'warning')
            return redirect(url_for('auth.login'))

        login_user(user, remember=form.remember_me.data)
        user.last_login = datetime.utcnow()
        db.session.commit()
        
        next_page = request.args.get('next')
        if not next_page or urlsplit(next_page).netloc != '':
            next_page = url_for('dashboard.index')
        return redirect(next_page)

    return render_template('auth/login.html', form=form)

@auth_bp.route('/logout')
@login_required
def logout():
    logout_user()
    flash('You have been logged out successfully.', 'info')
    return redirect(url_for('auth.login'))

@auth_bp.route('/users', methods=['GET', 'POST'])
@login_required
@roles_required('Admin')
def manage_users():
    form = UserCreateForm()
    users = User.query.all()

    if form.validate_on_submit():
        existing_user = User.query.filter_by(username=form.username.data).first()
        if existing_user:
            flash(f"Username '{form.username.data}' is already taken.", "danger")
            return redirect(url_for('auth.manage_users'))

        new_user = User(
            username=form.username.data,
            full_name=form.full_name.data,
            email=form.email.data or None,
            is_active=form.is_active.data
        )
        new_user.set_password(form.password.data)

        role = Role.query.filter_by(name=form.role.data).first()
        if role:
            new_user.roles.append(role)

        db.session.add(new_user)
        db.session.commit()
        flash(f"User '{new_user.username}' created successfully!", "success")
        return redirect(url_for('auth.manage_users'))

    return render_template('auth/users.html', users=users, form=form)

@auth_bp.route('/users/toggle/<int:id>')
@login_required
@roles_required('Admin')
def toggle_user_status(id):
    user = db.session.get(User, id)
    if not user:
        flash("User not found.", "danger")
        return redirect(url_for('auth.manage_users'))

    if user.id == current_user.id:
        flash("You cannot deactivate your own account.", "warning")
        return redirect(url_for('auth.manage_users'))

    user.is_active = not user.is_active
    db.session.commit()
    status_str = "activated" if user.is_active else "deactivated"
    flash(f"User '{user.username}' has been {status_str}.", "info")
    return redirect(url_for('auth.manage_users'))