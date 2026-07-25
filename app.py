from flask import Flask, render_template, request, redirect, session, flash, send_file, jsonify
from flask_mysqldb import MySQL
import os
import json
from datetime import datetime
from reportlab.lib.pagesizes import letter, A4
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, Image, PageBreak
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors
from reportlab.lib.units import inch
from reportlab.lib.enums import TA_CENTER, TA_RIGHT, TA_LEFT
import io
# ================= 5.1 ✅ secure_filename import =================
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.secret_key = "amazon123"

# ================= UPLOAD FOLDERS =================
app.config['UPLOAD_FOLDER'] = 'static/images'             # Product Images
app.config['PROFILE_UPLOAD_FOLDER'] = 'static/profile_images'  # Profile Images

app.config['MYSQL_HOST'] = 'localhost'
app.config['MYSQL_USER'] = 'root'
app.config['MYSQL_PASSWORD'] = ''
app.config['MYSQL_DB'] = 'amazon'

mysql = MySQL(app)

# ================= LOGIN (सामान्य + Admin) =================
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        cur = mysql.connection.cursor()
        cur.execute(
            "SELECT id, name, email, role FROM users WHERE email=%s AND password=%s",
            (email, password)
        )
        user = cur.fetchone()
        cur.close()

        if user:
            session['user_id'] = user[0]
            session['user'] = user[1]
            session['user_email'] = user[2]
            session['role'] = user[3]

            if user[3] == 'admin':
                return redirect('/admin')
            else:
                return redirect('/')
        else:
            flash("Invalid Email or Password", "danger")
            return render_template('login.html')

    return render_template('login.html')


# ================= ADMIN LOGIN =================
@app.route('/admin_login', methods=['GET', 'POST'])
def admin_login():
    if request.method == 'POST':
        email = request.form['email']
        password = request.form['password']

        cur = mysql.connection.cursor()
        cur.execute(
            "SELECT id, name, email, role FROM users WHERE email=%s AND password=%s AND role='admin'",
            (email, password)
        )
        admin = cur.fetchone()
        cur.close()

        if admin:
            session['user_id'] = admin[0]
            session['user'] = admin[1]
            session['user_email'] = admin[2]
            session['role'] = admin[3]
            flash("Admin Login Successful", "success")
            return redirect('/admin')
        else:
            flash("Invalid Admin Credentials", "danger")
            return render_template('admin_login.html')

    return render_template('admin_login.html')


# ================= REGISTER =================
@app.route('/register', methods=['POST'])
def register():
    name = request.form['name']
    email = request.form['email']
    password = request.form['password']

    cur = mysql.connection.cursor()
    cur.execute(
        "INSERT INTO users(name, email, password, role) VALUES(%s, %s, %s, 'user')",
        (name, email, password)
    )
    mysql.connection.commit()
    cur.close()

    flash("Registration successful! Please login.", "success")
    return redirect('/login')


# ================= LOGOUT =================
@app.route('/logout')
def logout():
    role = session.get('role')
    session.clear()
    flash("You have been logged out.", "info")
    if role == 'admin':
        return redirect('/admin_login')
    else:
        return redirect('/login')


# ================= HOME PAGE =================
@app.route('/')
def home():
    if 'user' not in session:
        return redirect('/login')

    query = request.args.get('q')
    cur = mysql.connection.cursor()

    if query:
        search_term = f"%{query}%"
        cur.execute("""
            SELECT * FROM products
            WHERE product_name LIKE %s OR category LIKE %s
        """, (search_term, search_term))
    else:
        cur.execute("SELECT * FROM products")

    products = cur.fetchall()
    cur.close()
    return render_template("amazon.html", products=products)


# ================= PRODUCT DETAIL =================
@app.route('/product/<int:id>')
def product_detail(id):
    if 'user' not in session:
        return redirect('/login')

    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM products WHERE id=%s", (id,))
    product = cur.fetchone()
    cur.close()

    if not product:
        flash("Product not found.", "danger")
        return redirect('/')

    return render_template("product_detail.html", product=product)


# ================= ACCOUNT =================
@app.route('/account')
def account():
    if 'user' not in session:
        return redirect('/login')

    user_id = session.get('user_id')

    cur = mysql.connection.cursor()
    cur.execute("""
    SELECT id,
           name,
           email,
           mobile,
           address,
           created_at,
           profile_image
    FROM users
    WHERE id=%s
""", (user_id,))
    row = cur.fetchone()
    cur.close()

    if not row:
        flash("User not found.", "danger")
        return redirect('/')

    user = {
    "id": row[0],
    "name": row[1],
    "email": row[2],
    "mobile": row[3],
    "address": row[4],
    "created_at": row[5],
    "profile_image": row[6]
}
    

    return render_template("account.html", user=user)


# ================= EDIT ACCOUNT =================
@app.route('/edit_account', methods=['GET', 'POST'])
def edit_account():
    if 'user' not in session:
        return redirect('/login')

    user_id = session.get('user_id')
    if not user_id:
        flash("User not found.", "danger")
        return redirect('/')

    cur = mysql.connection.cursor()

    if request.method == 'POST':
        name = request.form['name']
        email = request.form['email']
        mobile = request.form.get('mobile', '')
        address = request.form.get('address', '')

        cur.execute("""
            UPDATE users
            SET name=%s, email=%s, mobile=%s, address=%s
            WHERE id=%s
        """, (name, email, mobile, address, user_id))

        mysql.connection.commit()
        cur.close()

        session['user'] = name
        flash("✅ Profile updated successfully!", "success")
        return redirect('/account')

    else:
        try:
            cur.execute("""
                SELECT id, name, email, mobile, address, created_at
                FROM users WHERE id=%s
            """, (user_id,))
            user = cur.fetchone()
        except:
            cur.execute("SELECT id, name, email FROM users WHERE id=%s", (user_id,))
            row = cur.fetchone()
            if row:
                user = {
                    'id': row[0],
                    'name': row[1],
                    'email': row[2],
                    'mobile': '',
                    'address': '',
                    'created_at': None
                }
            else:
                user = None
        cur.close()

        if not user:
            flash("User not found.", "danger")
            return redirect('/')

        return render_template("edit_account.html", user=user)


# ================= ADMIN PROFILE =================
@app.route('/admin_profile')
def admin_profile():
    if 'user' not in session or session.get('role') != 'admin':
        flash("Access Denied.", "danger")
        return redirect('/admin_login')
    
    user_id = session.get('user_id')
    cur = mysql.connection.cursor()
    cur.execute("SELECT id, name, email, mobile, address, created_at FROM users WHERE id=%s", (user_id,))
    admin_data = cur.fetchone()
    cur.close()
    
    if not admin_data:
        flash("Admin not found.", "danger")
        return redirect('/admin')
    
    return render_template("admin_profile.html", admin=admin_data)


# ================= ADMIN PANEL =================
@app.route('/admin')
def admin():
    if 'user' not in session or session.get('role') != 'admin':
        flash("Access Denied. Admin login required.", "danger")
        return redirect('/admin_login')

    cur = mysql.connection.cursor()

    # Products
    cur.execute("SELECT * FROM products")
    products = cur.fetchall()

    # Store Status
    cur.execute("SELECT store_status FROM store_settings WHERE id=1")
    store_status = cur.fetchone()[0]

    cur.close()

    return render_template(
        "admin.html",
        products=products,
        store_status=store_status
    )


# ================= CART =================
@app.route('/cart')
def cart():
    return render_template("cart.html")


# ================= CHECKOUT (UPDATED) =================
@app.route('/checkout')
def checkout():
    if 'user' not in session:
        return redirect('/login')

    cur = mysql.connection.cursor()
    cur.execute("SELECT store_status FROM store_settings WHERE id=1")
    store_status = cur.fetchone()[0]
    cur.close()

    if store_status == "Closed":
        flash("🚫 Store is currently closed. Please visit later.", "warning")
        return redirect('/')

    return render_template("checkout.html")


# ================= ADD PRODUCT =================
@app.route('/add_product', methods=['POST'])
def add_product():
    if 'user' not in session or session.get('role') != 'admin':
        flash("Unauthorized", "danger")
        return redirect('/admin_login')

    name = request.form['name']
    price = request.form['price']
    qty = request.form['qty']
    category = request.form['category']
    description = request.form['description']

    image = request.files['image']
    filename = image.filename
    image.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))

    cur = mysql.connection.cursor()
    cur.execute("""
    INSERT INTO products
    (product_name, price, quantity, category, description, image, status)
    VALUES(%s, %s, %s, %s, %s, %s, 'Available')
""", (name, price, qty, category, description, filename))

    mysql.connection.commit()
    cur.close()

    flash("✅ Product Added Successfully", "success")
    return redirect('/admin')


# ================= DELETE PRODUCT =================
@app.route('/delete_product/<int:id>')
def delete_product(id):
    if 'user' not in session or session.get('role') != 'admin':
        flash("Unauthorized", "danger")
        return redirect('/admin_login')

    cur = mysql.connection.cursor()
    cur.execute("SELECT image FROM products WHERE id=%s", (id,))
    product = cur.fetchone()

    if product:
        image_path = os.path.join(app.config['UPLOAD_FOLDER'], product[0])
        if os.path.exists(image_path):
            os.remove(image_path)

    cur.execute("DELETE FROM products WHERE id=%s", (id,))
    mysql.connection.commit()
    cur.close()

    flash("✅ Product Deleted Successfully", "success")
    return redirect('/admin')


# ================= EDIT PRODUCT (GET) =================
@app.route('/edit_product/<int:id>')
def edit_product(id):
    if 'user' not in session or session.get('role') != 'admin':
        flash("Unauthorized", "danger")
        return redirect('/admin_login')

    cur = mysql.connection.cursor()
    cur.execute("SELECT * FROM products WHERE id=%s", (id,))
    product = cur.fetchone()
    cur.close()

    return render_template("edit_product.html", product=product)


# ================= UPDATE PRODUCT =================
@app.route('/update_product/<int:id>', methods=['POST'])
def update_product(id):
    if 'user' not in session or session.get('role') != 'admin':
        flash("Unauthorized", "danger")
        return redirect('/admin_login')

    name = request.form['name']
    price = request.form['price']
    qty = request.form['qty']
    category = request.form['category']
    description = request.form['description']

    cur = mysql.connection.cursor()

    image = request.files['image']

    if image and image.filename != "":
        filename = image.filename
        image.save(os.path.join(app.config['UPLOAD_FOLDER'], filename))

        cur.execute("""
            UPDATE products
            SET product_name=%s,
                price=%s,
                quantity=%s,
                category=%s,
                description=%s,
                image=%s
            WHERE id=%s
        """, (name, price, qty, category, description, filename, id))
    else:
        cur.execute("""
            UPDATE products
            SET product_name=%s,
                price=%s,
                quantity=%s,
                category=%s,
                description=%s
            WHERE id=%s
        """, (name, price, qty, category, description, id))

    mysql.connection.commit()
    cur.close()

    flash("Product Updated Successfully", "success")
    return redirect('/admin')


# ================= PLACE ORDER =================
@app.route('/place_order', methods=['POST'])
def place_order():
    customer_name = request.form['customer_name']
    mobile = request.form['mobile']
    address = request.form['address']
    payment_method = request.form['payment_method']
    total_amount = request.form['total_amount']
    cart_items = request.form.get('cart_items', '[]')
    user_email = session.get('user_email', '')

    cur = mysql.connection.cursor()

    cur.execute("""
        INSERT INTO orders
        (customer_name, mobile, address, payment_method, total_amount, status, user_email)
        VALUES (%s, %s, %s, %s, %s, %s, %s)
    """, (customer_name, mobile, address, payment_method, total_amount, 'Pending', user_email))

    mysql.connection.commit()
    order_id = cur.lastrowid

    try:
        items = json.loads(cart_items)
        for item in items:
            cur.execute("""
                INSERT INTO order_items
                (order_id, product_id, product_name, price, quantity)
                VALUES (%s, %s, %s, %s, %s)
            """, (order_id, item.get('id', 0), item.get('name', ''), item.get('price', 0), item.get('qty', 1)))
        mysql.connection.commit()
    except:
        pass

    cur.execute("""
        SELECT id, customer_name, mobile, address, payment_method,
               total_amount, order_date, status
        FROM orders WHERE id = %s
    """, (order_id,))

    order = cur.fetchone()
    cur.close()

    return render_template("order_success.html", order=order)


# ================= MY ORDERS =================
@app.route('/orders')
def orders():
    if 'user' not in session:
        return redirect('/login')

    cur = mysql.connection.cursor()
    user_email = session.get('user_email', '')

    cur.execute("""
        SELECT id, customer_name, total_amount, order_date, status
        FROM orders
        WHERE user_email = %s
        ORDER BY order_date DESC
    """, (user_email,))

    orders = cur.fetchall()
    cur.close()

    return render_template("orders.html", orders=orders)


# ================= ORDER DETAILS =================
@app.route('/order_details/<int:order_id>')
def order_details(order_id):
    if 'user' not in session:
        return redirect('/login')

    cur = mysql.connection.cursor()

    cur.execute("""
        SELECT id, customer_name, mobile, address, payment_method,
               total_amount, order_date, status
        FROM orders WHERE id = %s
    """, (order_id,))
    order = cur.fetchone()

    if not order:
        flash("Order not found.", "danger")
        return redirect('/orders')

    cur.execute("""
        SELECT product_name, price, quantity
        FROM order_items WHERE order_id = %s
    """, (order_id,))
    items = cur.fetchall()

    cur.close()
    return render_template("order_details.html", order=order, items=items)


# ================= CANCEL ORDER (UPDATED WITH SECURITY CHECK) =================
@app.route('/cancel_order/<int:order_id>')
def cancel_order(order_id):
    if 'user' not in session:
        return redirect('/login')

    cur = mysql.connection.cursor()

    # Check order status
    cur.execute("SELECT status FROM orders WHERE id=%s", (order_id,))
    result = cur.fetchone()
    if not result:
        cur.close()
        flash("Order not found.", "danger")
        return redirect('/orders')
    
    status = result[0]
    if status != "Pending":
        cur.close()
        flash("🚫 Order cannot be cancelled after it has been accepted.", "warning")
        return redirect('/orders')

    # Delete order items first
    cur.execute(
        "DELETE FROM order_items WHERE order_id=%s",
        (order_id,)
    )

    # Delete order
    cur.execute(
        "DELETE FROM orders WHERE id=%s",
        (order_id,)
    )

    mysql.connection.commit()
    cur.close()

    flash("✅ Order Cancelled Successfully", "success")
    return redirect('/orders')


# ================= ADMIN ORDERS =================
@app.route('/admin_orders')
def admin_orders():
    if 'user' not in session or session.get('role') != 'admin':
        return redirect('/admin_login')

    cur = mysql.connection.cursor()

    cur.execute("""
        SELECT id,
               customer_name,
               mobile,
               total_amount,
               payment_method,
               order_date,
               status
        FROM orders
        ORDER BY order_date DESC
    """)

    orders = cur.fetchall()
    cur.close()

    return render_template("admin_orders.html", orders=orders)


# ================= ACCEPT ORDER =================
@app.route('/accept_order/<int:order_id>')
def accept_order(order_id):
    if 'user' not in session or session.get('role') != 'admin':
        return redirect('/admin_login')

    cur = mysql.connection.cursor()

    cur.execute("""
        UPDATE orders
        SET status='Accepted'
        WHERE id=%s
    """, (order_id,))

    mysql.connection.commit()
    cur.close()

    flash("Order Accepted Successfully", "success")

    return redirect('/admin_orders')


# ================= REJECT ORDER =================
@app.route('/reject_order/<int:order_id>')
def reject_order(order_id):
    if 'user' not in session or session.get('role') != 'admin':
        return redirect('/admin_login')

    cur = mysql.connection.cursor()

    cur.execute("""
        UPDATE orders
        SET status='Rejected'
        WHERE id=%s
    """, (order_id,))

    mysql.connection.commit()
    cur.close()

    flash("Order Rejected Successfully", "warning")

    return redirect('/admin_orders')


# ================= 🆕 PACK ORDER (UPDATED AS PER YOUR REQUEST) =================
@app.route('/pack_order/<int:order_id>')
def pack_order(order_id):
    cur = mysql.connection.cursor()
    cur.execute("UPDATE orders SET status='Packed' WHERE id=%s", (order_id,))
    mysql.connection.commit()
    cur.close()
    return redirect('/admin_orders')


# ================= SHIP ORDER =================
@app.route('/ship_order/<int:order_id>')
def ship_order(order_id):
    if 'user' not in session or session.get('role') != 'admin':
        return redirect('/admin_login')

    cur = mysql.connection.cursor()

    cur.execute("""
        UPDATE orders
        SET status='Shipped'
        WHERE id=%s
    """, (order_id,))

    mysql.connection.commit()
    cur.close()

    flash("Order Shipped Successfully", "success")

    return redirect('/admin_orders')


# ================= DELIVER ORDER =================
@app.route('/deliver_order/<int:order_id>')
def deliver_order(order_id):
    if 'user' not in session or session.get('role') != 'admin':
        return redirect('/admin_login')

    cur = mysql.connection.cursor()

    cur.execute("""
        UPDATE orders
        SET status='Delivered'
        WHERE id=%s
    """, (order_id,))

    mysql.connection.commit()
    cur.close()

    flash("Order Delivered Successfully", "success")

    return redirect('/admin_orders')


# ================= 🆕 PRODUCT STATUS TOGGLE (NEW) =================
@app.route("/product_status/<int:id>/<status>")
def product_status(id, status):
    if 'user' not in session or session.get('role') != 'admin':
        return redirect('/admin_login')

    cur = mysql.connection.cursor()

    cur.execute(
        "UPDATE products SET status=%s WHERE id=%s",
        (status, id)
    )

    mysql.connection.commit()
    cur.close()

    flash("Product status updated successfully.", "success")
    return redirect('/admin')


# ================= ✅ CHECK PRODUCT STATUS (FOR CART) =================
@app.route("/check_product/<int:id>")
def check_product(id):
    cur = mysql.connection.cursor()
    cur.execute("SELECT status FROM products WHERE id=%s", (id,))
    product = cur.fetchone()
    cur.close()

    if product:
        return jsonify({"status": product[0]})

    return jsonify({"status": "Not Available"})


# ================= TOGGLE STORE =================
@app.route('/toggle_store')
def toggle_store():
    if 'user' not in session or session.get('role') != 'admin':
        return redirect('/admin_login')

    cur = mysql.connection.cursor()

    cur.execute("SELECT store_status FROM store_settings WHERE id=1")
    status = cur.fetchone()[0]

    if status == "Open":
        cur.execute("""
            UPDATE store_settings
            SET store_status='Closed'
            WHERE id=1
        """)
    else:
        cur.execute("""
            UPDATE store_settings
            SET store_status='Open'
            WHERE id=1
        """)

    mysql.connection.commit()
    cur.close()

    return redirect('/admin')


# ================= DOWNLOAD INVOICE =================
@app.route('/download_invoice/<int:order_id>')
def download_invoice(order_id):
    if 'user' not in session:
        return redirect('/login')

    cur = mysql.connection.cursor()

    cur.execute("""
        SELECT id, customer_name, mobile, address, payment_method,
               total_amount, order_date, status
        FROM orders WHERE id = %s
    """, (order_id,))
    order = cur.fetchone()

    if not order:
        flash("Order not found.", "danger")
        return redirect('/orders')

    cur.execute("""
        SELECT product_name, price, quantity
        FROM order_items WHERE order_id = %s
    """, (order_id,))
    items = cur.fetchall()
    cur.close()

    # ------------------------------------------------------------
    # PDF GENERATION
    # ------------------------------------------------------------
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4,
                            rightMargin=72, leftMargin=72,
                            topMargin=72, bottomMargin=72)
    styles = getSampleStyleSheet()
    story = []

    # ---------- CUSTOM STYLES ----------
    logo_style = ParagraphStyle(
        'LogoStyle',
        parent=styles['Heading1'],
        fontSize=28,
        textColor=colors.HexColor('#ff9900'),
        alignment=TA_LEFT,
        spaceAfter=0
    )
    company_style = ParagraphStyle(
        'CompanyStyle',
        parent=styles['Normal'],
        fontSize=10,
        textColor=colors.black,
        alignment=TA_RIGHT,
        spaceAfter=2
    )
    invoice_title_style = ParagraphStyle(
        'InvoiceTitle',
        parent=styles['Heading2'],
        fontSize=18,
        textColor=colors.HexColor('#232f3e'),
        alignment=TA_CENTER,
        spaceAfter=20
    )
    section_style = ParagraphStyle(
        'SectionStyle',
        parent=styles['Heading3'],
        fontSize=14,
        textColor=colors.HexColor('#232f3e'),
        spaceAfter=10
    )
    bold_label_style = ParagraphStyle(
        'BoldLabel',
        parent=styles['Normal'],
        fontSize=10,
        fontName='Helvetica-Bold',
        textColor=colors.black
    )
    normal_style = ParagraphStyle(
        'Normal',
        parent=styles['Normal'],
        fontSize=10,
        textColor=colors.black
    )

    # ---------- HEADER ----------
    logo_paragraph = Paragraph("🛒 Amazon Clone", logo_style)
    company_html = "Email: trilokeshsarode@gmail.com<br/>Phone: +91 9325031710"
    company_para = Paragraph(company_html, company_style)

    header_data = [[logo_paragraph, company_para]]
    header_table = Table(header_data, colWidths=[3.5*inch, 2.5*inch])
    header_table.setStyle(TableStyle([
        ('VALIGN', (0,0), (-1,-1), 'TOP'),
        ('ALIGN', (0,0), (0,0), 'LEFT'),
        ('ALIGN', (1,0), (1,0), 'RIGHT'),
        ('LEFTPADDING', (0,0), (0,0), 0),
        ('RIGHTPADDING', (1,0), (1,0), 0),
    ]))
    story.append(header_table)
    story.append(Spacer(1, 0.2*inch))

    # ---------- INVOICE TITLE ----------
    story.append(Paragraph("TAX INVOICE", invoice_title_style))
    story.append(Spacer(1, 0.1*inch))

    # ---------- INVOICE INFO ----------
    invoice_info_data = [
        ["Invoice #", f"{order[0]:05d}"],
        ["Order ID", f"{order[0]:05d}"],
        ["Order Date", order[6].strftime('%d-%b-%Y %I:%M %p') if order[6] else 'N/A'],
        ["Payment Method", order[4]],
        ["Order Status", order[7]]
    ]
    info_table_data = []
    for label, value in invoice_info_data:
        info_table_data.append([
            Paragraph(f"<b>{label}</b>", bold_label_style),
            Paragraph(str(value), normal_style)
        ])
    info_table = Table(info_table_data, colWidths=[1.5*inch, 3.5*inch])
    info_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.white),
        ('GRID', (0,0), (-1,-1), 0.5, colors.lightgrey),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('PADDING', (0,0), (-1,-1), 6),
        ('FONTNAME', (0,0), (0,-1), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,-1), 10),
    ]))
    story.append(info_table)
    story.append(Spacer(1, 0.2*inch))

    # ---------- CUSTOMER DETAILS ----------
    customer_data = [
        ["Customer Name", order[1]],
        ["Mobile Number", order[2]],
        ["Address", order[3]]
    ]
    cust_table_data = []
    for label, value in customer_data:
        cust_table_data.append([
            Paragraph(f"<b>{label}</b>", bold_label_style),
            Paragraph(str(value), normal_style)
        ])
    cust_table = Table(cust_table_data, colWidths=[1.5*inch, 3.5*inch])
    cust_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,-1), colors.HexColor('#f0f4f8')),
        ('BOX', (0,0), (-1,-1), 1, colors.HexColor('#232f3e')),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('PADDING', (0,0), (-1,-1), 6),
        ('FONTNAME', (0,0), (0,-1), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,-1), 10),
    ]))
    story.append(Paragraph("<b>Customer Details</b>", section_style))
    story.append(cust_table)
    story.append(Spacer(1, 0.2*inch))

    # ---------- PRODUCT TABLE ----------
    story.append(Paragraph("<b>Order Items</b>", section_style))

    table_data = []
    table_data.append([
        Paragraph("<b>Sr. No.</b>", styles['Normal']),
        Paragraph("<b>Product Name</b>", styles['Normal']),
        Paragraph("<b>Price</b>", styles['Normal']),
        Paragraph("<b>Quantity</b>", styles['Normal']),
        Paragraph("<b>Total</b>", styles['Normal'])
    ])
    sr = 1
    for item in items:
        total = item[1] * item[2]
        table_data.append([
            str(sr),
            item[0],
            f"₹{item[1]:,.2f}",
            str(item[2]),
            f"₹{total:,.2f}"
        ])
        sr += 1

    prod_table = Table(table_data, colWidths=[0.8*inch, 2.5*inch, 1.2*inch, 1.0*inch, 1.5*inch])
    prod_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#232f3e')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
        ('ALIGN', (0,0), (-1,-1), 'CENTER'),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,0), 11),
        ('BOTTOMPADDING', (0,0), (-1,0), 8),
        ('BACKGROUND', (0,1), (-1,-2), colors.beige),
        ('GRID', (0,0), (-1,-2), 0.5, colors.grey),
        ('VALIGN', (0,0), (-1,-1), 'MIDDLE'),
        ('PADDING', (0,0), (-1,-1), 4),
        ('FONTSIZE', (0,1), (-1,-1), 10),
    ]))

    grand_total = order[5]
    grand_total_str = f"₹{grand_total:,.2f}"
    grand_data = [['', '', '', 'Grand Total', grand_total_str]]
    grand_table = Table(grand_data, colWidths=[0.8*inch, 2.5*inch, 1.2*inch, 1.0*inch, 1.5*inch])
    grand_table.setStyle(TableStyle([
        ('BACKGROUND', (0,0), (-1,0), colors.HexColor('#ff9900')),
        ('TEXTCOLOR', (0,0), (-1,0), colors.whitesmoke),
        ('ALIGN', (0,0), (-1,0), 'CENTER'),
        ('FONTNAME', (0,0), (-1,0), 'Helvetica-Bold'),
        ('FONTSIZE', (0,0), (-1,0), 12),
        ('PADDING', (0,0), (-1,0), 6),
        ('BOX', (0,0), (-1,0), 1, colors.black),
    ]))

    story.append(prod_table)
    story.append(Spacer(1, 0.02*inch))
    story.append(grand_table)
    story.append(Spacer(1, 0.3*inch))

    # ---------- FOOTER ----------
    footer_style = ParagraphStyle(
        'Footer',
        parent=styles['Normal'],
        fontSize=11,
        textColor=colors.grey,
        alignment=TA_CENTER,
        spaceAfter=10
    )
    story.append(Paragraph("Thank you for shopping with Amazon Clone", footer_style))
    footer_style2 = ParagraphStyle(
        'Footer2',
        parent=styles['Normal'],
        fontSize=10,
        textColor=colors.grey,
        alignment=TA_CENTER
    )
    story.append(Paragraph("Customer Care: trilokeshsarode@gmail.com", footer_style2))

    doc.build(story)
    buffer.seek(0)

    return send_file(buffer,
                     as_attachment=True,
                     download_name=f"Invoice_{order[0]}.pdf",
                     mimetype='application/pdf')


# ================= 5.2 ✅ UPLOAD PROFILE PHOTO =================
@app.route("/upload_profile", methods=["POST"])
def upload_profile():

    if 'user' not in session:
        return redirect('/login')

    file = request.files.get("profile_image")

    if file and file.filename != "":

        filename = secure_filename(file.filename)

        # Ensure profile folder exists
        os.makedirs(app.config['PROFILE_UPLOAD_FOLDER'], exist_ok=True)

        file.save(os.path.join(app.config['PROFILE_UPLOAD_FOLDER'], filename))

        cur = mysql.connection.cursor()

        cur.execute(
            "UPDATE users SET profile_image=%s WHERE email=%s",
            (filename, session['user_email'])  # वापरकर्त्याच्या email ने update
        )

        mysql.connection.commit()
        cur.close()

        flash("✅ Profile photo updated successfully!", "success")
    else:
        flash("❌ No file selected or invalid file.", "danger")

    return redirect('/account')


# ================= RUN =================
if __name__ == "__main__":
    app.run(debug=True)