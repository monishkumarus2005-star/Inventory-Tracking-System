"""
Inventory Tracking System - Main Application Entry Point
Flask application with modular blueprints architecture
"""

import os
import sys

# Add the parent directory to Python path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from flask import Flask
from flask_sqlalchemy import SQLAlchemy
from flask_login import LoginManager
from flask_wtf.csrf import CSRFProtect
from datetime import timedelta

# Initialize Flask extensions
db = SQLAlchemy()
login_manager = LoginManager()
csrf = CSRFProtect()

def create_app(config_name='development'):
    """Application factory function"""
    app = Flask(__name__)
    
    # Load configuration
    try:
        from config.config import (DB_HOST, DB_PORT, DB_USER, DB_PASSWORD, DB_NAME, 
                                 SECRET_KEY, DEBUG, UPLOAD_FOLDER, MAX_CONTENT_LENGTH)
    except ImportError:
        # Fallback configuration if config import fails
        DB_HOST = 'localhost'
        DB_PORT = 3306
        DB_USER = 'root'
        DB_PASSWORD = ''
        DB_NAME = 'inventory_tracking'
        SECRET_KEY = 'dev-secret-key-change-in-production'
        DEBUG = True
        UPLOAD_FOLDER = 'uploads'
        MAX_CONTENT_LENGTH = 16 * 1024 * 1024
    app.config['SECRET_KEY'] = SECRET_KEY
    app.config['DEBUG'] = DEBUG
    app.config['SQLALCHEMY_DATABASE_URI'] = f'mysql+pymysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}'
    app.config['SQLALCHEMY_TRACK_MODIFICATIONS'] = False
    app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER
    app.config['MAX_CONTENT_LENGTH'] = MAX_CONTENT_LENGTH
    app.config['PERMANENT_SESSION_LIFETIME'] = timedelta(hours=24)
    
    # Initialize extensions
    db.init_app(app)
    login_manager.init_app(app)
    csrf.init_app(app)
    
    # Configure login manager
    login_manager.login_view = 'user.login'
    login_manager.login_message = 'Please log in to access this page.'
    login_manager.login_message_category = 'info'
    
    @login_manager.user_loader
    def load_user(user_id):
        try:
            from app.models.database import User
            return User.query.get(int(user_id))
        except ImportError:
            return None
    
    # Register blueprints
    try:
        from app.modules.user_management.routes import user_bp
        from app.modules.inventory_management.routes import inventory_bp
        from app.modules.rule_engine.routes import rule_bp
        from app.modules.expiry_detection.routes import expiry_bp
        from app.modules.stock_optimization.routes import stock_bp
        from app.modules.alert_notification.routes import alert_bp
        from app.modules.database_management.routes import db_bp
        
        app.register_blueprint(user_bp, url_prefix='/auth')
        app.register_blueprint(inventory_bp, url_prefix='/inventory')
        app.register_blueprint(rule_bp, url_prefix='/rules')
        app.register_blueprint(expiry_bp, url_prefix='/expiry')
        app.register_blueprint(stock_bp, url_prefix='/stock')
        app.register_blueprint(alert_bp, url_prefix='/alerts')
        app.register_blueprint(db_bp, url_prefix='/database')
    except ImportError as e:
        print(f"Warning: Could not import blueprints: {e}")
    
    # Main routes
    @app.route('/')
    def index():
        from flask import render_template, redirect, url_for, session
        if 'user_id' in session:
            return redirect(url_for('dashboard'))
        return redirect(url_for('user.login'))
    
    @app.route('/dashboard')
    def dashboard():
        from flask import render_template, session
        if 'user_id' not in session:
            from flask import redirect, url_for
            return redirect(url_for('user.login'))
        return render_template('dashboard/dashboard.html')
    
    # Error handlers
    @app.errorhandler(404)
    def not_found_error(error):
        from flask import render_template
        return render_template('errors/404.html'), 404
    
    @app.errorhandler(500)
    def internal_error(error):
        from flask import render_template
        db.session.rollback()
        return render_template('errors/500.html'), 500
    
    return app

if __name__ == '__main__':
    app = create_app()
    app.run(host='0.0.0.0', port=5000, debug=True)
