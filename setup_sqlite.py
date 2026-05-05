"""
SQLite Database Setup for Inventory System
Fallback solution when MySQL is not available
"""

import sqlite3
import os
from datetime import datetime, date
from werkzeug.security import generate_password_hash

def create_sqlite_database():
    """Create SQLite database with sample data"""
    
    # Database file path
    db_path = 'inventory_sqlite.db'
    
    # Remove existing database if it exists
    if os.path.exists(db_path):
        os.remove(db_path)
    
    # Create connection
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    print("🔧 Creating SQLite database...")
    
    # Create tables
    # Users table
    cursor.execute('''
        CREATE TABLE users (
            user_id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'Staff',
            first_name TEXT NOT NULL,
            last_name TEXT NOT NULL,
            is_active BOOLEAN DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            last_login TIMESTAMP
        )
    ''')
    
    # Categories table
    cursor.execute('''
        CREATE TABLE categories (
            category_id INTEGER PRIMARY KEY AUTOINCREMENT,
            category_name TEXT UNIQUE NOT NULL,
            description TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')
    
    # Products table
    cursor.execute('''
        CREATE TABLE products (
            product_id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            category_id INTEGER NOT NULL,
            quantity INTEGER NOT NULL DEFAULT 0,
            unit TEXT DEFAULT 'pieces',
            manufacture_date DATE,
            expiry_date DATE,
            min_stock INTEGER NOT NULL DEFAULT 10,
            max_stock INTEGER NOT NULL DEFAULT 1000,
            unit_price REAL DEFAULT 0.00,
            supplier TEXT,
            description TEXT,
            status TEXT DEFAULT 'Normal',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            created_by INTEGER,
            FOREIGN KEY (category_id) REFERENCES categories(category_id),
            FOREIGN KEY (created_by) REFERENCES users(user_id)
        )
    ''')
    
    # Stock movements table
    cursor.execute('''
        CREATE TABLE stock_movements (
            movement_id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER NOT NULL,
            movement_type TEXT NOT NULL,
            quantity INTEGER NOT NULL,
            reference_number TEXT,
            reason TEXT,
            created_by INTEGER NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (product_id) REFERENCES products(product_id),
            FOREIGN KEY (created_by) REFERENCES users(user_id)
        )
    ''')
    
    # Alerts table
    cursor.execute('''
        CREATE TABLE alerts (
            alert_id INTEGER PRIMARY KEY AUTOINCREMENT,
            product_id INTEGER,
            alert_type TEXT NOT NULL,
            message TEXT NOT NULL,
            severity TEXT NOT NULL,
            is_read BOOLEAN DEFAULT 0,
            is_resolved BOOLEAN DEFAULT 0,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            resolved_at TIMESTAMP,
            resolved_by INTEGER,
            FOREIGN KEY (product_id) REFERENCES products(product_id),
            FOREIGN KEY (resolved_by) REFERENCES users(user_id)
        )
    ''')
    
    print("✅ Tables created successfully!")
    
    # Insert sample data
    
    # Insert categories
    categories = [
        ('Electronics', 'Electronic devices and components'),
        ('Food & Beverages', 'Perishable and non-perishable food items'),
        ('Medicine', 'Pharmaceutical products and medicines'),
        ('Clothing', 'Apparel and accessories'),
        ('Office Supplies', 'Stationery and office equipment'),
        ('Cleaning Supplies', 'Cleaning and maintenance products'),
        ('Raw Materials', 'Raw materials for production'),
        ('Others', 'Miscellaneous items')
    ]
    
    cursor.executemany('''
        INSERT INTO categories (category_name, description) VALUES (?, ?)
    ''', categories)
    
    # Insert users
    users = [
        ('admin', 'admin@inventory.com', generate_password_hash('admin123'), 'Admin', 'System', 'Administrator'),
        ('john_staff', 'john@company.com', generate_password_hash('admin123'), 'Staff', 'John', 'Smith'),
        ('jane_staff', 'jane@company.com', generate_password_hash('admin123'), 'Staff', 'Jane', 'Doe')
    ]
    
    cursor.executemany('''
        INSERT INTO users (username, email, password_hash, role, first_name, last_name) VALUES (?, ?, ?, ?, ?, ?)
    ''', users)
    
    # Insert products
    products = [
        ('Laptop Dell XPS 15', 1, 25, 'pieces', '2024-01-15', '2025-01-15', 5, 50, 1299.99, 'Dell Technologies', 'High-performance laptop', 1),
        ('Wireless Mouse Logitech', 1, 150, 'pieces', '2023-06-01', '2024-06-01', 20, 200, 29.99, 'Logitech', 'Ergonomic wireless mouse', 1),
        ('Office Paper A4', 5, 500, 'reams', '2023-12-01', '2025-12-01', 50, 1000, 15.99, 'Paper Corp', 'Quality A4 office paper', 1),
        ('Coffee Beans Premium', 2, 30, 'kg', '2024-01-01', '2024-07-01', 10, 100, 25.50, 'Coffee Roasters', 'Premium arabica coffee', 1),
        ('Milk Fresh', 2, 45, 'liters', '2024-01-20', '2024-02-10', 20, 80, 3.99, 'Local Dairy', 'Fresh whole milk', 1),
        ('Paracetamol 500mg', 3, 200, 'boxes', '2023-08-15', '2025-08-15', 50, 500, 8.99, 'Pharma Corp', 'Paracetamol tablets', 1),
        ('Hand Sanitizer', 6, 80, 'bottles', '2023-11-01', '2024-11-01', 25, 150, 4.50, 'CleanCo', 'Alcohol-based hand sanitizer', 1),
        ('Face Masks', 6, 300, 'boxes', '2023-09-01', '2024-03-01', 100, 500, 12.99, 'MedSupply', 'Disposable face masks', 1),
        ('Steel Rods', 7, 1000, 'kg', '2023-12-15', '2026-12-15', 200, 2000, 2.50, 'Metal Works', 'Steel rods for construction', 1),
        ('Plastic Containers', 8, 600, 'pieces', '2024-01-10', '2027-01-10', 100, 1000, 5.99, 'Container Co', 'Food-grade plastic containers', 1),
        # Products that will trigger alerts
        ('Yogurt Strawberry', 2, 25, 'cups', '2024-01-10', '2024-02-05', 15, 100, 2.50, 'Dairy Farm', 'Strawberry flavored yogurt', 1),
        ('Bread Whole Wheat', 2, 8, 'loaves', '2024-01-25', '2024-02-02', 10, 50, 3.99, 'Bakery Fresh', 'Whole wheat bread', 1),
        ('Orange Juice', 2, 5, 'liters', '2023-12-01', '2024-01-15', 10, 50, 4.99, 'Juice Factory', 'Fresh orange juice', 1),
        ('Pens Blue', 5, 3, 'boxes', '2023-10-01', '2025-10-01', 10, 100, 7.99, 'Stationery Plus', 'Blue ballpoint pens', 1),
        ('Notebooks', 5, 1500, 'pieces', '2023-11-01', '2025-11-01', 100, 800, 2.99, 'Paper Corp', 'Spiral notebooks', 1)
    ]
    
    cursor.executemany('''
        INSERT INTO products (name, category_id, quantity, unit, manufacture_date, expiry_date, min_stock, max_stock, unit_price, supplier, description, created_by) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
    ''', products)
    
    # Insert some stock movements
    stock_movements = [
        (1, 'IN', 50, 'PO-2024-001', 'Initial stock purchase', 1),
        (1, 'OUT', 25, 'SO-2024-001', 'Sold to customer', 2),
        (2, 'IN', 200, 'PO-2024-002', 'Bulk purchase', 1),
        (3, 'IN', 100, 'PO-2024-003', 'Monthly supply', 1),
        (4, 'OUT', 20, 'SO-2024-002', 'Office consumption', 3),
        (5, 'IN', 50, 'PO-2024-004', 'Weekly delivery', 1)
    ]
    
    cursor.executemany('''
        INSERT INTO stock_movements (product_id, movement_type, quantity, reference_number, reason, created_by) VALUES (?, ?, ?, ?, ?, ?)
    ''', stock_movements)
    
    # Insert alerts
    alerts = [
        (12, 'Low Stock', 'Product "Pens Blue" is below minimum stock level. Current: 3, Minimum: 10', 'Medium', 0, 0),
        (13, 'Overstock', 'Product "Notebooks" exceeds maximum stock level. Current: 1500, Maximum: 800', 'Low', 0, 0),
        (11, 'Expired', 'Product "Orange Juice" has expired. Expiry date: 2024-01-15', 'High', 0, 0),
        (9, 'Near Expiry', 'Product "Yogurt Strawberry" will expire in 10 days. Expiry date: 2024-02-05', 'Medium', 0, 0)
    ]
    
    cursor.executemany('''
        INSERT INTO alerts (product_id, alert_type, message, severity, is_read, is_resolved) VALUES (?, ?, ?, ?, ?, ?)
    ''', alerts)
    
    # Commit changes
    conn.commit()
    conn.close()
    
    print("✅ Sample data inserted successfully!")
    print(f"✅ SQLite database created: {os.path.abspath(db_path)}")
    
    # Update configuration for SQLite
    config_content = '''# SQLite Configuration for Inventory Tracking System
DB_HOST = 'localhost'
DB_PORT = 3306
DB_USER = 'root'
DB_PASSWORD = ''
DB_NAME = 'inventory_tracking'

# Flask Configuration
SECRET_KEY = 'your-secret-key-here-change-in-production'
DEBUG = True

# SQLite Database (Fallback)
SQLITE_DATABASE = 'inventory_sqlite.db'

# Application Configuration
UPLOAD_FOLDER = 'uploads'
MAX_CONTENT_LENGTH = 16 * 1024 * 1024  # 16MB max file size

# Rule Engine Configuration
EXPIRY_WARNING_DAYS = 15
RULE_EVALUATION_INTERVAL = 'daily'  # 'daily' or 'on_update'

# Session Configuration
SESSION_TYPE = 'filesystem'
SESSION_PERMANENT = False
SESSION_USE_SIGNER = True
SESSION_KEY_PREFIX = 'inventory_'
'''
    
    with open('config/config_sqlite.py', 'w') as f:
        f.write(config_content)
    
    print("✅ SQLite configuration created: config/config_sqlite.py")
    
    # Display summary
    print("\n📊 Database Summary:")
    cursor = sqlite3.connect(db_path).cursor()
    
    cursor.execute("SELECT COUNT(*) FROM users")
    user_count = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM products")
    product_count = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM categories")
    category_count = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM alerts")
    alert_count = cursor.fetchone()[0]
    
    print(f"   Users: {user_count}")
    print(f"   Products: {product_count}")
    print(f"   Categories: {category_count}")
    print(f"   Alerts: {alert_count}")
    
    print("\n🎉 SQLite database setup complete!")
    print("💡 You can now run the application with SQLite database")
    print("📝 Use 'python sqlite_app.py' to run with SQLite")

if __name__ == '__main__':
    create_sqlite_database()
