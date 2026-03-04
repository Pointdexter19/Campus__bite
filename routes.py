from flask import render_template, redirect, url_for, flash, request
from flask_login import login_user, logout_user, login_required, current_user
from werkzeug.security import generate_password_hash, check_password_hash
from app import app, db
from models import User, Stall, MenuItem

# ─── HOME ─────────────────────────────────────────────
@app.route('/')
def home():
    return render_template('home.html')

# ─── SIGNUP ───────────────────────────────────────────
@app.route('/signup', methods=['GET', 'POST'])
def signup():
    if request.method == 'POST':
        name     = request.form.get('name')
        email    = request.form.get('email')
        password = request.form.get('password')
        role     = request.form.get('role')
        room_no  = request.form.get('room_no')
        phone    = request.form.get('phone')
        existing_user = User.query.filter_by(email=email).first()
        if existing_user:
            flash('Email already registered!', 'danger')
            return redirect(url_for('signup'))
        hashed_pw = generate_password_hash(password)
        new_user = User(name=name, email=email, password=hashed_pw,
                        role=role, room_no=room_no, phone=phone)
        db.session.add(new_user)
        db.session.commit()
        flash('Account created! Please login.', 'success')
        return redirect(url_for('login'))
    return render_template('signup.html')

# ─── LOGIN ────────────────────────────────────────────
@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        email    = request.form.get('email')
        password = request.form.get('password')
        user = User.query.filter_by(email=email).first()
        if not user or not check_password_hash(user.password, password):
            flash('Invalid email or password!', 'danger')
            return redirect(url_for('login'))
        login_user(user)
        flash(f'Welcome back, {user.name}!', 'success')
        if user.role == 'stall_owner':
            return redirect(url_for('stall_dashboard'))
        else:
            return redirect(url_for('home'))
    return render_template('login.html')

# ─── LOGOUT ───────────────────────────────────────────
@app.route('/logout')
@login_required
def logout():
    logout_user()
    flash('Logged out!', 'success')
    return redirect(url_for('login'))

# ─── ALL STALLS ───────────────────────────────────────
@app.route('/stalls')
def stalls():
    all_stalls = Stall.query.filter_by(is_open=True).all()
    return render_template('stalls.html', stalls=all_stalls)

# ─── SINGLE STALL MENU ────────────────────────────────
@app.route('/stall/<int:stall_id>')
def stall_menu(stall_id):
    stall = Stall.query.get_or_404(stall_id)
    menu_items = MenuItem.query.filter_by(stall_id=stall_id, is_available=True).all()
    return render_template('stall_menu.html', stall=stall, menu_items=menu_items)

# ─── STALL DASHBOARD ──────────────────────────────────
@app.route('/stall/dashboard')
@login_required
def stall_dashboard():
    if current_user.role != 'stall_owner':
        flash('Access denied!', 'danger')
        return redirect(url_for('home'))
    stall = Stall.query.filter_by(owner_id=current_user.id).first()
    menu_items = MenuItem.query.filter_by(stall_id=stall.id).all() if stall else []
    return render_template('stall_dashboard.html', stall=stall, menu_items=menu_items)

# ─── CREATE STALL ─────────────────────────────────────
@app.route('/stall/create', methods=['GET', 'POST'])
@login_required
def create_stall():
    if current_user.role != 'stall_owner':
        flash('Access denied!', 'danger')
        return redirect(url_for('home'))
    if request.method == 'POST':
        name        = request.form.get('name')
        description = request.form.get('description')
        category    = request.form.get('category')
        new_stall = Stall(name=name, description=description,
                          category=category, owner_id=current_user.id)
        db.session.add(new_stall)
        db.session.commit()
        flash('Stall created!', 'success')
        return redirect(url_for('stall_dashboard'))
    return render_template('create_stall.html')

# ─── ADD MENU ITEM ────────────────────────────────────
@app.route('/stall/add-item', methods=['GET', 'POST'])
@login_required
def add_menu_item():
    if current_user.role != 'stall_owner':
        flash('Access denied!', 'danger')
        return redirect(url_for('home'))
    stall = Stall.query.filter_by(owner_id=current_user.id).first()
    if not stall:
        flash('Create your stall first!', 'warning')
        return redirect(url_for('create_stall'))
    if request.method == 'POST':
        name        = request.form.get('name')
        description = request.form.get('description')
        price       = float(request.form.get('price'))
        category    = request.form.get('category')
        new_item = MenuItem(name=name, description=description,
                            price=price, category=category, stall_id=stall.id)
        db.session.add(new_item)
        db.session.commit()
        flash(f'{name} added to menu!', 'success')
        return redirect(url_for('stall_dashboard'))
    return render_template('add_menu_item.html')

# ─── DELETE MENU ITEM ─────────────────────────────────
@app.route('/stall/delete-item/<int:item_id>')
@login_required
def delete_menu_item(item_id):
    item = MenuItem.query.get_or_404(item_id)
    db.session.delete(item)
    db.session.commit()
    flash('Item deleted!', 'success')
    return redirect(url_for('stall_dashboard'))

from flask import session
from models import Order, OrderItem

# ─── ADD TO CART ──────────────────────────────────────
@app.route('/cart/add/<int:item_id>')
@login_required
def add_to_cart(item_id):
    item = MenuItem.query.get_or_404(item_id)

    # initialize cart in session if empty
    if 'cart' not in session:
        session['cart'] = {}

    cart = session['cart']
    key  = str(item_id)

    if key in cart:
        cart[key]['quantity'] += 1
    else:
        cart[key] = {
            'name'     : item.name,
            'price'    : item.price,
            'quantity' : 1,
            'stall_id' : item.stall_id
        }

    session['cart'] = cart
    session.modified = True
    flash(f'{item.name} added to cart! 🛒', 'success')
    return redirect(request.referrer or url_for('stalls'))


# ─── VIEW CART ────────────────────────────────────────
@app.route('/cart')
@login_required
def view_cart():
    cart  = session.get('cart', {})
    total = sum(v['price'] * v['quantity'] for v in cart.values())
    return render_template('cart.html', cart=cart, total=total)


# ─── REMOVE FROM CART ─────────────────────────────────
@app.route('/cart/remove/<item_id>')
@login_required
def remove_from_cart(item_id):
    cart = session.get('cart', {})
    if item_id in cart:
        del cart[item_id]
        session['cart'] = cart
        session.modified = True
        flash('Item removed!', 'info')
    return redirect(url_for('view_cart'))


# ─── PLACE ORDER ──────────────────────────────────────
@app.route('/order/place', methods=['POST'])
@login_required
def place_order():
    cart             = session.get('cart', {})
    delivery_address = request.form.get('delivery_address')
    payment_method   = request.form.get('payment_method')

    if not cart:
        flash('Your cart is empty!', 'warning')
        return redirect(url_for('stalls'))

    # all items must be from same stall
    stall_ids = set(v['stall_id'] for v in cart.values())
    if len(stall_ids) > 1:
        flash('Order items must be from the same stall!', 'danger')
        return redirect(url_for('view_cart'))

    stall_id    = list(stall_ids)[0]
    total_price = sum(v['price'] * v['quantity'] for v in cart.values())

    # create order
    new_order = Order(
        total_price      = total_price,
        payment_method   = payment_method,
        delivery_address = delivery_address,
        student_id       = current_user.id,
        stall_id         = stall_id
    )
    db.session.add(new_order)
    db.session.flush()  # get order id before commit

    # create order items
    for item_id, details in cart.items():
        order_item = OrderItem(
            order_id     = new_order.id,
            menu_item_id = int(item_id),
            quantity     = details['quantity'],
            price        = details['price']
        )
        db.session.add(order_item)

    db.session.commit()

    # clear cart
    session.pop('cart', None)
    flash(f'Order placed! 🎉 Total: ₹{total_price}', 'success')
    return redirect(url_for('my_orders'))


# ─── MY ORDERS (student) ──────────────────────────────
@app.route('/orders')
@login_required
def my_orders():
    orders = Order.query.filter_by(student_id=current_user.id)\
                        .order_by(Order.date_ordered.desc()).all()
    return render_template('my_orders.html', orders=orders)


# ─── STALL ORDERS (stall owner sees incoming orders) ──
@app.route('/stall/orders')
@login_required
def stall_orders():
    if current_user.role != 'stall_owner':
        flash('Access denied!', 'danger')
        return redirect(url_for('home'))
    stall  = Stall.query.filter_by(owner_id=current_user.id).first()
    orders = Order.query.filter_by(stall_id=stall.id)\
                        .order_by(Order.date_ordered.desc()).all()
    return render_template('stall_orders.html', orders=orders)


# ─── UPDATE ORDER STATUS (stall owner) ───────────────
@app.route('/stall/order/update/<int:order_id>', methods=['POST'])
@login_required
def update_order_status(order_id):
    order        = Order.query.get_or_404(order_id)
    order.order_status = request.form.get('status')
    db.session.commit()
    flash('Order status updated!', 'success')
    return redirect(url_for('stall_orders'))