from functools import wraps
from flask import flash, redirect, url_for, request
from flask_login import current_user

def roles_required(*roles):
    def decorator(f):
        @wraps(f)
        def decorated_function(*args, **kwargs):
            if not current_user.is_authenticated:
                return redirect(url_for('auth.login', next=request.url))
            
            user_roles = [role.name for role in current_user.roles]
            if not any(role in user_roles for role in roles):
                flash("Access denied: You do not have permission to access this page.", "danger")
                return redirect(url_for('dashboard.index'))
            
            return f(*args, **kwargs)
        return decorated_function
    return decorator