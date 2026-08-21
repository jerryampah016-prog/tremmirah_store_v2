import os
import requests
from flask import Flask, render_template, request, redirect, url_for, flash, session
from flask_sqlalchemy import SQLAlchemy
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = 'tremmirah360_secure_admin_key'

# Configure SQLite Database
app.config['SQLALCHEMY_DATABASE_URI'] = 'sqlite:///store.db'
app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
db = SQLAlchemy(app)

UPLOAD_FOLDER = 'static/uploads'
ALLOWED_EXTENSIONS = {'png', 'jpg', 'jpeg', 'webp'}
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

os.makedirs(UPLOAD_FOLDER, exist_ok=True)

# Admin credentials & Contact
ADMIN_USERNAME = "tremmirah360"
ADMIN_PASSWORD = "password123"
ADMIN_PHONE = "233594455312"  # Formatted for WhatsApp URL


# Database Models
class Product(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    price = db.Column(db.String(50), nullable=False)
    seller = db.Column(db.String(100), nullable=False)
    description = db.Column(db.Text, nullable=False)
    image = db.Column(db.String(100), nullable=False)


class Order(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    product_title = db.Column(db.String(100), nullable=False)
    selected_size = db.Column(db.String(50), nullable=False)
    customer_name = db.Column(db.String(100), nullable=False)
    customer_phone = db.Column(db.String(50), nullable=False)
    status = db.Column(db.String(50), default='Pending')


with app.app_context():
    db.create_all()


def allowed_file(filename):
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in ALLOWED_EXTENSIONS


# SMS Function using mNotify API
def send_admin_sms(product_title, size, customer_name, customer_phone):
    api_key = "YOUR_MNOTIFY_API_KEY"  # Replace with your mNotify API key when ready
    message = f"New Order! Item: {product_title} | Size: {size} | Customer: {customer_name} ({customer_phone})"

    url = f"https://api.mnotify.com/api/sms/quick?key={api_key}"
    payload = {
        "recipient": [ADMIN_PHONE],
        "sender": "Tremmirah360",
        "message": message
    }

    try:
        requests.post(url, json=payload)
    except Exception as e:
        print("SMS Error:", e)


@app.route('/')
def index():
    products = Product.query.all()
    return render_template('index.html', products=products)


@app.route('/product/<int:product_id>', methods=['GET', 'POST'])
def product_detail(product_id):
    product = Product.query.get_or_404(product_id)
    if request.method == 'POST':
        size = request.form.get('size')
        name = request.form.get('name')
        phone = request.form.get('phone')

        # 1. Save order to permanent SQLite database
        new_order = Order(
            product_title=product.title,
            selected_size=size,
            customer_name=name,
            customer_phone=phone
        )
        db.session.add(new_order)
        db.session.commit()

        # 2. Send SMS text alert to your sister's phone
        send_admin_sms(product.title, size, name, phone)

        # 3. Redirect to WhatsApp order chat
        whatsapp_message = f"Hello Tremmirah360, I want to order: *{product.title}* | Size: *{size}* | Name: {name} | Phone: {phone}"
        whatsapp_url = f"https://wa.me/{ADMIN_PHONE}?text={whatsapp_message}"

        return redirect(whatsapp_url)

    return render_template('product_detail.html', product=product)


@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        username = request.form.get('username')
        password = request.form.get('password')
        if username == ADMIN_USERNAME and password == ADMIN_PASSWORD:
            session['admin_logged_in'] = True
            flash('Welcome back, Admin!', 'success')
            return redirect(url_for('admin_dashboard'))
        else:
            flash('Invalid username or password.', 'danger')
    return render_template('login.html')


@app.route('/admin')
def admin_dashboard():
    if not session.get('admin_logged_in'):
        flash('Restricted Area: Please log in as Admin.', 'danger')
        return redirect(url_for('login'))

    products = Product.query.all()
    orders = Order.query.all()
    return render_template('admin.html', products=products, orders=orders)


@app.route('/logout')
def logout():
    session.pop('admin_logged_in', None)
    flash('Logged out successfully.', 'success')
    return redirect(url_for('index'))


@app.route('/upload', methods=['GET', 'POST'])
def upload_product():
    if not session.get('admin_logged_in'):
        flash('Restricted Area: Please log in as Admin.', 'danger')
        return redirect(url_for('login'))

    if request.method == 'POST':
        title = request.form.get('title')
        price = request.form.get('price')
        seller = request.form.get('seller')
        description = request.form.get('description')
        file = request.files.get('image')

        if file and allowed_file(file.filename):
            filename = secure_filename(file.filename)
            file.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))

            new_product = Product(
                title=title,
                price=price,
                seller=seller,
                description=description,
                image=filename
            )
            db.session.add(new_product)
            db.session.commit()

            flash('Item published permanently!', 'success')
            return redirect(url_for('admin_dashboard'))
        else:
            flash('Invalid image format.', 'danger')

    return render_template('upload.html')


if __name__ == '__main__':
    app.run(debug=True)