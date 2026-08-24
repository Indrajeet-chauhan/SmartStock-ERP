from flask_wtf import FlaskForm
from wtforms import SelectField, DecimalField, StringField, SubmitField
from wtforms.validators import DataRequired, NumberRange, Length

class StockAdjustmentForm(FlaskForm):
    product_id = SelectField('Product', coerce=int, validators=[DataRequired()])
    warehouse_id = SelectField('Warehouse', coerce=int, validators=[DataRequired()])
    adjustment_type = SelectField(
        'Adjustment Type',
        choices=[
            ('IN', 'Stock IN (Add Stock)'),
            ('OUT', 'Stock OUT (Deduct / Damaged)'),
            ('CORRECTION', 'Direct Set (Exact Physical Count)')
        ],
        validators=[DataRequired()]
    )
    quantity = DecimalField('Quantity', validators=[DataRequired(), NumberRange(min=0.01)])
    reason = StringField('Reason / Reference Note', validators=[DataRequired(), Length(max=150)])
    submit = SubmitField('Update Stock')