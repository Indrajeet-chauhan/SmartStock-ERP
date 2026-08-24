import os
from app import create_app, db
from app.models.user import User, Role
from app.models.stock import Warehouse

app = create_app()

def init_db():
    with app.app_context():
        os.makedirs(app.instance_path, exist_ok=True)
        db.create_all()

        default_roles = ['Admin', 'Manager', 'Sales', 'StoreKeeper', 'Accountant']
        for r_name in default_roles:
            if not Role.query.filter_by(name=r_name).first():
                db.session.add(Role(name=r_name, description=f"{r_name} role"))

        if not Warehouse.query.filter_by(code='WH-MAIN').first():
            db.session.add(Warehouse(name='Main Warehouse', code='WH-MAIN', location='Central Store'))

        if not User.query.filter_by(username='admin').first():
            admin_user = User(
                username='admin',
                email='admin@smartstock.local',
                full_name='System Administrator'
            )
            admin_user.set_password('admin123')
            admin_role = Role.query.filter_by(name='Admin').first()
            if admin_role:
                admin_user.roles.append(admin_role)
            db.session.add(admin_user)

        db.session.commit()
        print(">>> Database initialized with default roles, warehouse, and admin account.")

if __name__ == '__main__':
    init_db()
    app.run(debug=True, port=5000)
