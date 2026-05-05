@echo off
REM Inventory Tracking System - Database Setup Script
REM This script sets up MySQL database and handles installation

echo ========================================
echo Database Setup for Inventory System
echo ========================================
echo.

REM Check if MySQL is available
mysql --version >nul 2>&1
if %errorlevel% equ 0 (
    echo ✅ MySQL found in PATH
    goto setup_database
)

echo ⚠️  MySQL not found in PATH
echo.
echo Please ensure MySQL is installed and accessible
echo.
echo Common MySQL installation paths:
echo - C:\Program Files\MySQL\MySQL Server 8.0\bin
echo - C:\Program Files\MySQL\MySQL Server 5.7\bin
echo - C:\xampp\mysql\bin
echo - C:\wamp64\bin\mysql\mysql8.0.xx\bin
echo.

set /p mysql_path="Enter MySQL bin directory path (or press Enter to skip): "
if "%mysql_path%"=="" goto try_xampp

echo Adding MySQL to PATH for this session...
set PATH=%PATH%;%mysql_path%

REM Test again
mysql --version >nul 2>&1
if %errorlevel% equ 0 (
    echo ✅ MySQL found in provided path
    goto setup_database
) else (
    echo ❌ MySQL still not accessible from provided path
    goto try_xampp
)

:try_xampp
echo.
echo Checking for XAMPP MySQL...
if exist "C:\xampp\mysql\bin\mysql.exe" (
    echo ✅ Found XAMPP MySQL
    set PATH=%PATH%;C:\xampp\mysql\bin
    goto setup_database
)

if exist "C:\wamp64\bin\mysql\mysql8.0.31\bin\mysql.exe" (
    echo ✅ Found WAMP MySQL
    set PATH=%PATH%;C:\wamp64\bin\mysql\mysql8.0.31\bin
    goto setup_database
)

echo.
echo ❌ MySQL not found. Please install MySQL first.
echo.
echo Installation Options:
echo 1. Download MySQL Community Server: https://dev.mysql.com/downloads/mysql/
echo 2. Install XAMPP (includes MySQL): https://www.apachefriends.org/
echo 3. Install WAMP Server: https://www.wampserver.com/
echo.
echo After installation, run this script again.
echo.
pause
exit /b 1

:setup_database
echo.
echo ========================================
echo Setting Up Database
echo ========================================
echo.

REM Get MySQL credentials
set /p mysql_user="MySQL username [root]: "
if "%mysql_user%"=="" set mysql_user=root

set /p mysql_password="MySQL password (press Enter if none): "

REM Test connection
echo Testing MySQL connection...
mysql -u%mysql_user% -p%mysql_password% -e "SELECT VERSION();" >nul 2>&1
if %errorlevel% neq 0 (
    echo ❌ Failed to connect to MySQL
    echo Please check:
    echo 1. MySQL server is running
    echo 2. Username and password are correct
    echo 3. User has necessary privileges
    echo.
    pause
    exit /b 1
)

echo ✅ MySQL connection successful!

REM Create database
echo.
echo Creating database and schema...
mysql -u%mysql_user% -p%mysql_password% < database\schemas\schema.sql
if %errorlevel% neq 0 (
    echo ❌ Failed to create database schema
    pause
    exit /b 1
)

echo ✅ Database schema created successfully!

REM Load sample data
echo.
echo Loading sample data...
mysql -u%mysql_user% -p%mysql_password% inventory_tracking < database\scripts\sample_data.sql
if %errorlevel% neq 0 (
    echo ⚠️  Failed to load sample data (database may still work)
) else (
    echo ✅ Sample data loaded successfully!
)

REM Update configuration
echo.
echo Updating configuration file...
echo # Database Configuration > config\config_temp.py
echo DB_HOST = 'localhost' >> config\config_temp.py
echo DB_PORT = 3306 >> config\config_temp.py
echo DB_USER = '%mysql_user%' >> config\config_temp.py
echo DB_PASSWORD = '%mysql_password%' >> config\config_temp.py
echo DB_NAME = 'inventory_tracking' >> config\config_temp.py
echo. >> config\config_temp.py

REM Append the rest of the original config
findstr /v "DB_HOST\|DB_PORT\|DB_USER\|DB_PASSWORD\|DB_NAME" config\config.py >> config\config_temp.py
move /y config\config_temp.py config\config.py >nul

echo ✅ Configuration updated!

REM Test the application
echo.
echo Testing application with new database...
cd backend
python -c "
import sys
sys.path.append('..')
try:
    from app import create_app
    app = create_app()
    with app.app_context():
        from app.models.database import Product, User
        user_count = User.query.count()
        product_count = Product.query.count()
        print(f'✅ Database connection successful!')
        print(f'✅ Users in database: {user_count}')
        print(f'✅ Products in database: {product_count}')
except Exception as e:
    print(f'❌ Error testing database: {e}')
    sys.exit(1)
"

if %errorlevel% neq 0 (
    echo ❌ Application test failed
    pause
    exit /b 1
)

echo.
echo ========================================
echo Database Setup Complete! 🎉
echo ========================================
echo.
echo Database Information:
echo - Host: localhost
echo - Port: 3306
echo - Database: inventory_tracking
echo - User: %mysql_user%
echo.
echo Default Login Credentials:
echo - Username: admin
echo - Password: admin123
echo.
echo To start the application:
echo 1. Activate virtual environment: venv\Scripts\activate
echo 2. Run: cd backend && python app.py
echo 3. Open: http://localhost:5000
echo.
echo Or run the debug script for easy testing:
echo debug.bat
echo.
pause
