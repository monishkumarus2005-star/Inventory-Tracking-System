"""
Database Models for Inventory Tracking System
SQLAlchemy models for all database tables
"""

from datetime import datetime, date
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash
from app import db

class User(UserMixin, db.Model):
    """User model for authentication and authorization"""
    __tablename__ = 'users'
    
    user_id = db.Column(db.Integer, primary_key=True)
    username = db.Column(db.String(50), unique=True, nullable=False)
    email = db.Column(db.String(100), unique=True, nullable=False)
    password_hash = db.Column(db.String(255), nullable=False)
    role = db.Column(db.Enum('Admin', 'Staff'), nullable=False, default='Staff')
    first_name = db.Column(db.String(50), nullable=False)
    last_name = db.Column(db.String(50), nullable=False)
    is_active = db.Column(db.Boolean, default=True)
    created_at = db.Column(db.TIMESTAMP, default=datetime.utcnow)
    updated_at = db.Column(db.TIMESTAMP, default=datetime.utcnow, onupdate=datetime.utcnow)
    last_login = db.Column(db.TIMESTAMP)
    
    # Relationships
    created_products = db.relationship('Product', backref='creator', lazy=True, foreign_keys='Product.created_by')
    stock_movements = db.relationship('StockMovement', backref='user', lazy=True, foreign_keys='StockMovement.created_by')
    resolved_alerts = db.relationship('Alert', backref='resolver', lazy=True, foreign_keys='Alert.resolved_by')
    
    def set_password(self, password):
        """Set password hash"""
        self.password_hash = generate_password_hash(password)
    
    def check_password(self, password):
        """Check password against hash"""
        return check_password_hash(self.password_hash, password)
    
    def get_full_name(self):
        """Get user's full name"""
        return f"{self.first_name} {self.last_name}"
    
    def is_admin(self):
        """Check if user is admin"""
        return self.role == 'Admin'
    
    def to_dict(self):
        """Convert user to dictionary"""
        return {
            'user_id': self.user_id,
            'username': self.username,
            'email': self.email,
            'role': self.role,
            'first_name': self.first_name,
            'last_name': self.last_name,
            'full_name': self.get_full_name(),
            'is_active': self.is_active,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'last_login': self.last_login.isoformat() if self.last_login else None
        }

class Category(db.Model):
    """Category model for product categorization"""
    __tablename__ = 'categories'
    
    category_id = db.Column(db.Integer, primary_key=True)
    category_name = db.Column(db.String(100), unique=True, nullable=False)
    description = db.Column(db.Text)
    created_at = db.Column(db.TIMESTAMP, default=datetime.utcnow)
    updated_at = db.Column(db.TIMESTAMP, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # Relationships
    products = db.relationship('Product', backref='category', lazy=True)
    
    def to_dict(self):
        """Convert category to dictionary"""
        return {
            'category_id': self.category_id,
            'category_name': self.category_name,
            'description': self.description,
            'product_count': len(self.products),
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class Product(db.Model):
    """Product model for inventory management"""
    __tablename__ = 'products'
    
    product_id = db.Column(db.Integer, primary_key=True)
    name = db.Column(db.String(200), nullable=False)
    category_id = db.Column(db.Integer, db.ForeignKey('categories.category_id'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False, default=0)
    unit = db.Column(db.String(50), default='pieces')
    manufacture_date = db.Column(db.Date)
    expiry_date = db.Column(db.Date)
    min_stock = db.Column(db.Integer, nullable=False, default=10)
    max_stock = db.Column(db.Integer, nullable=False, default=1000)
    unit_price = db.Column(db.DECIMAL(10, 2), default=0.00)
    supplier = db.Column(db.String(200))
    description = db.Column(db.Text)
    status = db.Column(db.Enum('Normal', 'Near Expiry', 'Expired', 'Low Stock', 'Overstock'), default='Normal')
    created_at = db.Column(db.TIMESTAMP, default=datetime.utcnow)
    updated_at = db.Column(db.TIMESTAMP, default=datetime.utcnow, onupdate=datetime.utcnow)
    created_by = db.Column(db.Integer, db.ForeignKey('users.user_id'))
    
    # Relationships
    stock_movements = db.relationship('StockMovement', backref='product', lazy=True, cascade='all, delete-orphan')
    alerts = db.relationship('Alert', backref='product', lazy=True, cascade='all, delete-orphan')
    rule_evaluations = db.relationship('RuleEvaluation', backref='product', lazy=True, cascade='all, delete-orphan')
    
    def get_days_to_expiry(self):
        """Calculate days until expiry"""
        if not self.expiry_date:
            return None
        today = date.today()
        delta = self.expiry_date - today
        return delta.days
    
    def is_near_expiry(self, warning_days=15):
        """Check if product is near expiry"""
        days = self.get_days_to_expiry()
        return days is not None and 0 < days <= warning_days
    
    def is_expired(self):
        """Check if product is expired"""
        days = self.get_days_to_expiry()
        return days is not None and days < 0
    
    def is_low_stock(self):
        """Check if product is low stock"""
        return self.quantity < self.min_stock
    
    def is_overstock(self):
        """Check if product is overstock"""
        return self.quantity > self.max_stock
    
    def update_status(self):
        """Update product status based on current conditions"""
        if self.is_expired():
            self.status = 'Expired'
        elif self.is_near_expiry():
            self.status = 'Near Expiry'
        elif self.is_low_stock():
            self.status = 'Low Stock'
        elif self.is_overstock():
            self.status = 'Overstock'
        else:
            self.status = 'Normal'
    
    def to_dict(self):
        """Convert product to dictionary"""
        return {
            'product_id': self.product_id,
            'name': self.name,
            'category_id': self.category_id,
            'category_name': self.category.category_name if self.category else None,
            'quantity': self.quantity,
            'unit': self.unit,
            'manufacture_date': self.manufacture_date.isoformat() if self.manufacture_date else None,
            'expiry_date': self.expiry_date.isoformat() if self.expiry_date else None,
            'days_to_expiry': self.get_days_to_expiry(),
            'min_stock': self.min_stock,
            'max_stock': self.max_stock,
            'unit_price': float(self.unit_price),
            'supplier': self.supplier,
            'description': self.description,
            'status': self.status,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'created_by': self.created_by,
            'creator_name': self.creator.get_full_name() if self.creator else None
        }

class StockMovement(db.Model):
    """Stock movement model for tracking inventory changes"""
    __tablename__ = 'stock_movements'
    
    movement_id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.product_id'), nullable=False)
    movement_type = db.Column(db.Enum('IN', 'OUT'), nullable=False)
    quantity = db.Column(db.Integer, nullable=False)
    reference_number = db.Column(db.String(100))
    reason = db.Column(db.String(200))
    created_by = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=False)
    created_at = db.Column(db.TIMESTAMP, default=datetime.utcnow)
    
    def to_dict(self):
        """Convert stock movement to dictionary"""
        return {
            'movement_id': self.movement_id,
            'product_id': self.product_id,
            'product_name': self.product.name if self.product else None,
            'movement_type': self.movement_type,
            'quantity': self.quantity,
            'reference_number': self.reference_number,
            'reason': self.reason,
            'created_by': self.created_by,
            'creator_name': self.user.get_full_name() if self.user else None,
            'created_at': self.created_at.isoformat() if self.created_at else None
        }

class Alert(db.Model):
    """Alert model for notification system"""
    __tablename__ = 'alerts'
    
    alert_id = db.Column(db.Integer, primary_key=True)
    product_id = db.Column(db.Integer, db.ForeignKey('products.product_id'))
    alert_type = db.Column(db.Enum('Near Expiry', 'Expired', 'Low Stock', 'Overstock'), nullable=False)
    message = db.Column(db.Text, nullable=False)
    severity = db.Column(db.Enum('Low', 'Medium', 'High', 'Critical'), nullable=False)
    is_read = db.Column(db.Boolean, default=False)
    is_resolved = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.TIMESTAMP, default=datetime.utcnow)
    resolved_at = db.Column(db.TIMESTAMP)
    resolved_by = db.Column(db.Integer, db.ForeignKey('users.user_id'))
    
    def to_dict(self):
        """Convert alert to dictionary"""
        return {
            'alert_id': self.alert_id,
            'product_id': self.product_id,
            'product_name': self.product.name if self.product else None,
            'alert_type': self.alert_type,
            'message': self.message,
            'severity': self.severity,
            'is_read': self.is_read,
            'is_resolved': self.is_resolved,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'resolved_at': self.resolved_at.isoformat() if self.resolved_at else None,
            'resolved_by': self.resolved_by,
            'resolver_name': self.resolver.get_full_name() if self.resolver else None
        }

class RuleEvaluation(db.Model):
    """Rule evaluation model for tracking rule execution"""
    __tablename__ = 'rule_evaluations'
    
    evaluation_id = db.Column(db.Integer, primary_key=True)
    rule_name = db.Column(db.String(100), nullable=False)
    product_id = db.Column(db.Integer, db.ForeignKey('products.product_id'))
    condition_met = db.Column(db.Boolean, nullable=False)
    action_taken = db.Column(db.Text)
    evaluated_at = db.Column(db.TIMESTAMP, default=datetime.utcnow)
    
    def to_dict(self):
        """Convert rule evaluation to dictionary"""
        return {
            'evaluation_id': self.evaluation_id,
            'rule_name': self.rule_name,
            'product_id': self.product_id,
            'product_name': self.product.name if self.product else None,
            'condition_met': self.condition_met,
            'action_taken': self.action_taken,
            'evaluated_at': self.evaluated_at.isoformat() if self.evaluated_at else None
        }

class UserSession(db.Model):
    """User session model for enhanced session management"""
    __tablename__ = 'user_sessions'
    
    session_id = db.Column(db.String(255), primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey('users.user_id'), nullable=False)
    ip_address = db.Column(db.String(45))
    user_agent = db.Column(db.Text)
    created_at = db.Column(db.TIMESTAMP, default=datetime.utcnow)
    expires_at = db.Column(db.TIMESTAMP, nullable=False)
    is_active = db.Column(db.Boolean, default=True)
    
    # Relationships
    user = db.relationship('User', backref='sessions')
    
    def is_expired(self):
        """Check if session is expired"""
        return datetime.utcnow() > self.expires_at
    
    def to_dict(self):
        """Convert session to dictionary"""
        return {
            'session_id': self.session_id,
            'user_id': self.user_id,
            'username': self.user.username if self.user else None,
            'ip_address': self.ip_address,
            'user_agent': self.user_agent,
            'created_at': self.created_at.isoformat() if self.created_at else None,
            'expires_at': self.expires_at.isoformat() if self.expires_at else None,
            'is_active': self.is_active
        }
