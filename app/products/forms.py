from flask_wtf import FlaskForm
from wtforms import StringField, DecimalField, IntegerField, SelectField, BooleanField, SubmitField
from wtforms.validators import DataRequired, Optional, NumberRange, Length

class CategoryForm(FlaskForm):
    name = StringField('Category Name', validators=[DataRequired(), Length(max=100)])
    parent_id = SelectField('Parent Category (Optional)', coerce=int, validators=[Optional()])
    submit = SubmitField('Save Category')

class ProductForm(FlaskForm):
    name = StringField('Product Name', validators=[DataRequired(), Length(max=200)])
    sku = StringField('SKU / Product Code', validators=[DataRequired(), Length(max=50)])
    barcode = StringField('Barcode (Optional)', validators=[Optional(), Length(max=100)])
    category_id = SelectField('Category', coerce=int, validators=[DataRequired()])
    hsn_code = StringField('HSN Code (Optional)', validators=[Optional(), Length(max=20)])
    unit = SelectField('Unit', choices=[('PCS', 'Pieces (PCS)'), ('BOX', 'Box'), ('KG', 'Kilogram (KG)'), ('MTR', 'Meter (MTR)'), ('SET', 'Set')], default='PCS')
    
    purchase_price = DecimalField('Purchase Price (₹)', default=0.0, validators=[NumberRange(min=0)])
    wholesale_price = DecimalField('Wholesale Price (₹)', default=0.0, validators=[NumberRange(min=0)])
    retail_price = DecimalField('Retail Price / Selling Price (₹)', default=0.0, validators=[NumberRange(min=0)])
    mrp = DecimalField('MRP (₹)', default=0.0, validators=[NumberRange(min=0)])
    gst_rate = SelectField('GST Rate (%)', choices=[('0', '0%'), ('5', '5%'), ('12', '12%'), ('18', '18%'), ('28', '28%')], default='18')

    min_stock_level = IntegerField('Min Stock Alert Level', default=10, validators=[NumberRange(min=0)])
    reorder_quantity = IntegerField('Reorder Quantity', default=50, validators=[NumberRange(min=1)])
    is_active = BooleanField('Active Product', default=True)
    
    submit = SubmitField('Save Product')