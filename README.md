# Rule-Based Inventory Tracking System

A comprehensive full-stack inventory management system built with Flask (Python), MySQL, and modern web technologies. Features rule-based automation, expiry detection, stock optimization, and real-time alerts.

## Features

### 🏗️ Modular Architecture
- **User Management**: Authentication, role-based access control (Admin/Staff)
- **Inventory Management**: Complete CRUD operations for products
- **Rule Engine**: IF-THEN rule-based logic evaluated daily or on data update
- **Expiry Detection**: Automated expiry tracking with shelf life calculations
- **Stock Optimization**: Inventory threshold monitoring and reorder warnings
- **Alert & Notifications**: Real-time alerts for critical inventory events
- **Database Management**: MySQL schema with secure connectivity

### 🎯 Rule Engine Logic
- **Near Expiry**: Alert if `(expiry_date − current_date) ≤ 15 days`
- **Expired**: Mark product if `expiry_date < current_date`
- **Low Stock**: Alert if `quantity < min_stock`
- **Overstock**: Alert if `quantity > max_stock`

## Technology Stack

### Backend
- **Framework**: Flask 2.3.3
- **Database**: MySQL with PyMySQL
- **Authentication**: Flask-Login, Flask-WTF
- **Security**: CSRF protection, password hashing
- **Architecture**: MVC pattern with Flask Blueprints

### Frontend
- **Languages**: HTML5, CSS3, JavaScript (ES6+)
- **Styling**: Custom CSS with CSS variables
- **Icons**: Font Awesome 6.0
- **Charts**: Chart.js for data visualization
- **AJAX**: Fetch API for dynamic updates

### Database
- **Engine**: MySQL 8.0+
- **Schema**: Normalized design with foreign keys
- **Features**: Indexes, constraints, triggers

## Project Structure

```
inventory_tracking_system/
├── backend/
│   ├── app.py                    # Main Flask application
│   └── app/
│       ├── models/
│       │   └── database.py       # SQLAlchemy models
│       └── modules/
│           ├── user_management/
│           │   └── routes.py     # User authentication routes
│           ├── inventory_management/
│           │   └── routes.py     # Product CRUD operations
│           ├── rule_engine/
│           │   └── routes.py     # Rule evaluation logic
│           ├── expiry_detection/
│           │   └── routes.py     # Expiry tracking
│           ├── stock_optimization/
│           │   └── routes.py     # Stock management
│           ├── alert_notification/
│           │   └── routes.py     # Alert system
│           └── database_management/
│               └── routes.py     # Database operations
├── frontend/
│   ├── static/
│   │   ├── css/
│   │   │   └── style.css        # Main stylesheet
│   │   └── js/
│   │       └── app.js           # Frontend JavaScript
│   └── templates/
│       ├── base.html             # Base template
│       ├── auth/
│       │   └── login.html        # Login page
│       ├── dashboard/
│       │   └── dashboard.html    # Main dashboard
│       └── inventory/
│           └── products.html     # Product management
├── database/
│   ├── schemas/
│   │   └── schema.sql           # Database schema
│   └── scripts/
│       └── sample_data.sql      # Sample data
├── config/
│   └── config.py                # Configuration file
├── requirements.txt              # Python dependencies
└── README.md                    # This file
```

## Installation & Setup (Windows)

### Prerequisites
- Python 3.8 or higher
- MySQL Server 8.0 or higher
- Git (optional)

### Step 1: Database Setup

1. **Install MySQL Server**
   ```bash
   # Download and install MySQL from https://dev.mysql.com/downloads/mysql/
   # During installation, set root password and remember it
   ```

2. **Create Database**
   ```sql
   -- Open MySQL Command Line Client
   mysql -u root -p
   
   -- Run the schema creation script
   source path/to/inventory_tracking_system/database/schemas/schema.sql;
   
   -- (Optional) Load sample data
   source path/to/inventory_tracking_system/database/scripts/sample_data.sql;
   ```

3. **Update Database Configuration**
   Edit `config/config.py`:
   ```python
   DB_HOST = 'localhost'
   DB_PORT = 3306
   DB_USER = 'root'
   DB_PASSWORD = 'your_mysql_password'  # Update this
   DB_NAME = 'inventory_tracking'
   ```

### Step 2: Backend Setup

1. **Navigate to Project Directory**
   ```bash
   cd "d:\3rd projects\sepm project\inventory_tracking_system"
   ```

2. **Create Virtual Environment**
   ```bash
   python -m venv venv
   venv\Scripts\activate
   ```

3. **Install Dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Test Database Connection**
   ```bash
   python -c "from backend.app import create_app; app = create_app(); print('Database connection successful!')"
   ```

### Step 3: Run the Application

1. **Start Flask Development Server**
   ```bash
   cd backend
   python app.py
   ```

2. **Access the Application**
   - Open browser: `http://localhost:5000`
   - Default admin login:
     - Username: `admin`
     - Password: `admin123`

### Step 4: Production Deployment (Optional)

For production deployment:

1. **Use a Production WSGI Server**
   ```bash
   pip install gunicorn
   gunicorn -w 4 -b 0.0.0.0:5000 app:app
   ```

2. **Configure Environment Variables**
   ```bash
   set FLASK_ENV=production
   set SECRET_KEY=your-secret-key-here
   ```

3. **Set Up Reverse Proxy (Nginx/Apache)**
   - Configure to serve static files directly
   - Proxy dynamic requests to Flask application

## Usage Guide

### For Administrators

1. **User Management**
   - Navigate to `/auth/users`
   - Add staff accounts with appropriate permissions
   - Manage user roles and access

2. **Product Management**
   - Add products via `/inventory/products/add`
   - Set appropriate stock thresholds
   - Update expiry dates for perishable items

3. **Rule Engine**
   - Access `/rules/dashboard` to view rule evaluations
   - Manually trigger rule evaluation: `/rules/evaluate`
   - Configure warning periods in settings

4. **Database Management**
   - View statistics at `/database/dashboard`
   - Export data via `/database/export`
   - Perform maintenance tasks

### For Staff Users

1. **Daily Operations**
   - View dashboard for overview
   - Process stock movements
   - Monitor alerts and notifications

2. **Inventory Tasks**
   - Add new products
   - Update stock levels
   - Track expiry dates

3. **Reporting**
   - View stock reports
   - Monitor product status
   - Generate alerts

## API Endpoints

### Authentication
- `POST /auth/login` - User login
- `POST /auth/logout` - User logout
- `GET /auth/api/current-user` - Get current user info

### Products
- `GET /inventory/api/products` - List products
- `GET /inventory/api/product/<id>` - Get product details
- `POST /inventory/api/products` - Create product
- `PUT /inventory/api/product/<id>` - Update product
- `DELETE /inventory/api/product/<id>` - Delete product

### Alerts
- `GET /alerts/api/alerts` - List alerts
- `GET /alerts/api/alerts/unread-count` - Get unread count
- `POST /alerts/api/alerts/<id>/resolve` - Resolve alert

### Rules
- `POST /rules/api/rules/evaluate` - Trigger rule evaluation
- `GET /rules/api/rules/product/<id>` - Evaluate product rules

## Configuration

### Environment Variables
```python
# Database Configuration
DB_HOST = 'localhost'
DB_PORT = 3306
DB_USER = 'root'
DB_PASSWORD = ''
DB_NAME = 'inventory_tracking'

# Flask Configuration
SECRET_KEY = 'your-secret-key-here'
DEBUG = True

# Rule Engine Configuration
EXPIRY_WARNING_DAYS = 15
RULE_EVALUATION_INTERVAL = 'daily'
```

### Customization
- Modify `config/config.py` for system settings
- Update CSS variables in `frontend/static/css/style.css`
- Extend rule engine logic in `backend/app/modules/rule_engine/routes.py`

## Troubleshooting

### Common Issues

1. **Database Connection Error**
   ```bash
   # Check MySQL service is running
   # Verify credentials in config.py
   # Ensure database exists
   ```

2. **Module Import Errors**
   ```bash
   # Activate virtual environment
   # Install all dependencies
   # Check Python path
   ```

3. **Permission Errors**
   ```bash
   # Run as administrator if needed
   # Check file permissions
   # Verify MySQL user privileges
   ```

### Debug Mode
Enable debug mode in `config/config.py`:
```python
DEBUG = True
```

### Logs
Check Flask application logs for error details.

## Security Considerations

1. **Change Default Passwords**
   - Update admin password immediately
   - Use strong passwords for all users

2. **Database Security**
   - Use dedicated database user
   - Limit database privileges
   - Enable SSL for database connections

3. **Web Security**
   - Use HTTPS in production
   - Keep dependencies updated
   - Implement rate limiting
   - Validate all inputs

## Contributing

1. Fork the repository
2. Create feature branch
3. Make changes
4. Test thoroughly
5. Submit pull request

## License

This project is for educational purposes. Feel free to modify and distribute.

## Support

For issues and questions:
- Check troubleshooting section
- Review logs for error details
- Verify configuration settings

---

**Built with ❤️ using Flask, MySQL, and modern web technologies**
