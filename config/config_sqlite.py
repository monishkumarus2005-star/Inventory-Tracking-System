# SQLite Configuration for Inventory Tracking System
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
