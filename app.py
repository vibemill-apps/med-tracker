import os
from datetime import datetime, date
from flask import Flask, render_template, request, redirect, url_for, session, flash
from flask_sqlalchemy import SQLAlchemy
from flask_wtf import FlaskForm
from wtforms import StringField, IntegerField, DateField, SubmitField
from wtforms.validators import DataRequired, NumberRange

app = Flask(__name__)
app.secret_key = os.environ.get('SECRET_KEY', 'dev-secret-key-change-in-production')
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///medications.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

# Models
class Medication(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(100), nullable=False)
    dosage = db.Column(db.String(50), nullable=False)
    frequency = db.Column(db.String(50), nullable=False)
    total_pills = db.Column(db.Integer, nullable=False)
    pills_remaining = db.Column(db.Integer, nullable=False)
    refill_threshold = db.Column(db.Integer, default=5)
    user = db.Column(db.String(100), nullable=False)
    created_at = db.Column(db.DateTime, default=datetime.utcnow)

class Appointment(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    date = db.Column(db.Date, nullable=False)
    description = db.Column(db.String(200), nullable=False)
    user = db.Column(db.String(100), nullable=False)

# Forms
class MedicationForm(FlaskForm):
    name = StringField('Medication Name', validators=[DataRequired()])
    dosage = StringField('Dosage (e.g., 1 tablet)', validators=[DataRequired()])
    frequency = StringField('Frequency (e.g., twice daily)', validators=[DataRequired()])
    total_pills = IntegerField('Total Pills', validators=[DataRequired(), NumberRange(min=1)])
    pills_remaining = IntegerField('Pills Remaining', validators=[DataRequired(), NumberRange(min=0)])
    refill_threshold = IntegerField('Refill Threshold (pills left to alert)', default=5)
    submit = SubmitField('Add Medication')

class AppointmentForm(FlaskForm):
    date = DateField('Date', validators=[DataRequired()])
    description = StringField('Description', validators=[DataRequired()])
    submit = SubmitField('Add Appointment')

# Helper: get current user from session
def get_user():
    return session.get('user')

# Routes
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        name = request.form.get('name')
        if name:
            session['user'] = name
            return redirect(url_for('index'))
        flash('Please enter your name.', 'warning')
    return render_template('login.html')

@app.route('/logout')
def logout():
    session.pop('user', None)
    return redirect(url_for('login'))

@app.route('/')
def index():
    user = get_user()
    if not user:
        return redirect(url_for('login'))
    medications = Medication.query.filter_by(user=user).all()
    appointments = Appointment.query.filter_by(user=user).order_by(Appointment.date).all()
    med_form = MedicationForm()
    appt_form = AppointmentForm()
    today = date.today()
    low_stock = [med for med in medications if med.pills_remaining <= med.refill_threshold]
    return render_template('index.html', medications=medications, appointments=appointments,
                           med_form=med_form, appt_form=appt_form, low_stock=low_stock, today=today)

@app.route('/medication/add', methods=['POST'])
def add_medication():
    user = get_user()
    if not user:
        return redirect(url_for('login'))
    form = MedicationForm()
    if form.validate_on_submit():
        med = Medication(
            name=form.name.data,
            dosage=form.dosage.data,
            frequency=form.frequency.data,
            total_pills=form.total_pills.data,
            pills_remaining=form.pills_remaining.data,
            refill_threshold=form.refill_threshold.data,
            user=user
        )
        db.session.add(med)
        db.session.commit()
        flash('Medication added!', 'success')
    else:
        flash('Error adding medication. Check input.', 'danger')
    return redirect(url_for('index'))

@app.route('/medication/<int:id>/delete', methods=['POST'])
def delete_medication(id):
    user = get_user()
    if not user:
        return redirect(url_for('login'))
    med = Medication.query.get_or_404(id)
    if med.user != user:
        flash('Unauthorized.', 'danger')
        return redirect(url_for('index'))
    db.session.delete(med)
    db.session.commit()
    flash('Medication deleted.', 'info')
    return redirect(url_for('index'))

@app.route('/medication/<int:id>/take', methods=['POST'])
def take_dose(id):
    user = get_user()
    if not user:
        return redirect(url_for('login'))
    med = Medication.query.get_or_404(id)
    if med.user != user:
        flash('Unauthorized.', 'danger')
        return redirect(url_for('index'))
    if med.pills_remaining > 0:
        med.pills_remaining -= 1
        db.session.commit()
        flash(f'Dose taken for {med.name}. Pills left: {med.pills_remaining}', 'success')
    else:
        flash('No pills remaining! Refill needed.', 'warning')
    return redirect(url_for('index'))

@app.route('/appointment/add', methods=['POST'])
def add_appointment():
    user = get_user()
    if not user:
        return redirect(url_for('login'))
    form = AppointmentForm()
    if form.validate_on_submit():
        appt = Appointment(
            date=form.date.data,
            description=form.description.data,
            user=user
        )
        db.session.add(appt)
        db.session.commit()
        flash('Appointment added!', 'success')
    else:
        flash('Error adding appointment.', 'danger')
    return redirect(url_for('index'))

@app.route('/appointment/<int:id>/delete', methods=['POST'])
def delete_appointment(id):
    user = get_user()
    if not user:
        return redirect(url_for('login'))
    appt = Appointment.query.get_or_404(id)
    if appt.user != user:
        flash('Unauthorized.', 'danger')
        return redirect(url_for('index'))
    db.session.delete(appt)
    db.session.commit()
    flash('Appointment deleted.', 'info')
    return redirect(url_for('index'))

if __name__ == '__main__':
    with app.app_context():
        db.create_all()
    app.run(debug=True)
# idk
# tweak
