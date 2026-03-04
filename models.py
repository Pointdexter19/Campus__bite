from app import db, login_manager
from flask_login import UserMixin
from datetime import datetime

@login_manager.user_loader
def load_user(user_id):
    from models import User
    return User.query.get(int(user_id))

class User(db.Model, UserMixin):
    id       = db.Column(db.Integer, primary_key=True)
    name     = db.Column(db.String(100), nullable=False)
    email    = db.Column(db.String(120), unique=True, nullable=False)
    password = db.Column(db.String(200), nullable=False)
    role     = db.Column(db.String(20), nullable=False, default='student')
    room_no  = db.Column(db.String(20), nullable=True)
    phone    = db.Column(db.String(15), nullable=True)
    stall    = db.relationship('Stall', backref='owner', lazy=True, uselist=False)
    orders   = db.relationship('Order', backref='customer', lazy=True)

class Stall(db.Model):
    id          = db.Column(db.Integer, primary_key=True)
    name        = db.Column(db.String(100), nullable=False)
    description = db.Column(db.String(200), nullable=True)
    category    = db.Column(db.String(50), nullable=False)
    image_file  = db.Column(db.String(200), nullable=True)
    is_open     = db.Column(db.Boolean, default=True)
    owner_id    = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    menu_items  = db.relationship('MenuItem', backref='stall', lazy=True)
    orders      = db.relationship('Order', backref='stall', lazy=True)

class MenuItem(db.Model):
    id           = db.Column(db.Integer, primary_key=True)
    name         = db.Column(db.String(100), nullable=False)
    description  = db.Column(db.String(200), nullable=True)
    price        = db.Column(db.Float, nullable=False)
    category     = db.Column(db.String(50), nullable=True)
    image_file   = db.Column(db.String(200), nullable=True)
    is_available = db.Column(db.Boolean, default=True)
    stall_id     = db.Column(db.Integer, db.ForeignKey('stall.id'), nullable=False)

class Order(db.Model):
    id               = db.Column(db.Integer, primary_key=True)
    total_price      = db.Column(db.Float, nullable=False)
    payment_method   = db.Column(db.String(20), nullable=False)
    payment_status   = db.Column(db.String(20), default='Pending')
    order_status     = db.Column(db.String(20), default='Placed')
    delivery_address = db.Column(db.String(100), nullable=False)
    date_ordered     = db.Column(db.DateTime, default=datetime.utcnow)
    student_id       = db.Column(db.Integer, db.ForeignKey('user.id'), nullable=False)
    stall_id         = db.Column(db.Integer, db.ForeignKey('stall.id'), nullable=False)
    items            = db.relationship('OrderItem', backref='order', lazy=True)

class OrderItem(db.Model):
    id           = db.Column(db.Integer, primary_key=True)
    quantity     = db.Column(db.Integer, nullable=False)
    price        = db.Column(db.Float, nullable=False)
    order_id     = db.Column(db.Integer, db.ForeignKey('order.id'), nullable=False)
    menu_item_id = db.Column(db.Integer, db.ForeignKey('menu_item.id'), nullable=False)
    menu_item    = db.relationship('MenuItem')