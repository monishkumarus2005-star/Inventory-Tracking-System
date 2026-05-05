@echo off
REM Inventory Tracking System - Debug and Run Script
REM This script helps debug and run the system

echo ========================================
echo Inventory Tracking System - Debug & Run
echo ========================================
echo.

REM Check Python
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Python is not installed
    echo Please install Python 3.8+ from https://python.org
    pause
    exit /b 1
)

echo Python found.
echo.

REM Check if we're in the right directory
if not exist "backend\app.py" (
    echo ERROR: Please run this script from the inventory_tracking_system directory
    pause
    exit /b 1
)

echo Current directory: %CD%
echo.

REM Menu
:menu
echo Choose an option:
echo 1. Run Test Application (Simple Version)
echo 2. Run Full Application (Requires MySQL)
echo 3. Install Dependencies
echo 4. Check Dependencies
echo 5. Test Database Connection
echo 6. View Project Structure
echo 7. Exit
echo.
set /p choice="Enter your choice (1-7): "

if "%choice%"=="1" goto run_test
if "%choice%"=="2" goto run_full
if "%choice%"=="3" goto install_deps
if "%choice%"=="4" goto check_deps
if "%choice%"=="5" goto test_db
if "%choice%"=="6" goto show_structure
if "%choice%"=="7" goto end

echo Invalid choice. Please try again.
goto menu

:run_test
echo.
echo ========================================
echo Running Test Application (Simple Version)
echo ========================================
echo.
echo This version uses SQLite and works without MySQL setup.
echo Login: admin / admin123
echo.
cd backend
python simple_app.py
cd ..
goto menu

:run_full
echo.
echo ========================================
echo Running Full Application
echo ========================================
echo.
echo Checking MySQL connection...
mysql --version >nul 2>&1
if %errorlevel% neq 0 (
    echo WARNING: MySQL command line not found
    echo Please ensure MySQL is installed and running
    echo.
    set /p continue="Continue anyway? (y/n): "
    if /i not "%continue%"=="y" goto menu
)

echo Starting full application...
cd backend
python app.py
cd ..
goto menu

:install_deps
echo.
echo ========================================
echo Installing Dependencies
echo ========================================
echo.
python -m pip install -r requirements.txt
echo.
echo Dependencies installation completed.
pause
goto menu

:check_deps
echo.
echo ========================================
echo Checking Dependencies
echo ========================================
echo.

echo Checking Flask...
python -c "import flask; print('✅ Flask:', flask.__version__)" 2>nul || echo "❌ Flask: Not installed"

echo Checking Flask-SQLAlchemy...
python -c "import flask_sqlalchemy; print('✅ Flask-SQLAlchemy: Installed')" 2>nul || echo "❌ Flask-SQLAlchemy: Not installed"

echo Checking Flask-Login...
python -c "import flask_login; print('✅ Flask-Login: Installed')" 2>nul || echo "❌ Flask-Login: Not installed"

echo Checking PyMySQL...
python -c "import pymysql; print('✅ PyMySQL: Installed')" 2>nul || echo "❌ PyMySQL: Not installed"

echo Checking bcrypt...
python -c "import bcrypt; print('✅ bcrypt: Installed')" 2>nul || echo "❌ bcrypt: Not installed"

echo.
pause
goto menu

:test_db
echo.
echo ========================================
echo Testing Database Connection
echo ========================================
echo.

echo Testing SQLite (for simple app)...
python -c "
import sqlite3
try:
    conn = sqlite3.connect('test.db')
    print('✅ SQLite: Working')
    conn.close()
except Exception as e:
    print('❌ SQLite:', str(e))
"

echo.
echo Testing MySQL (for full app)...
python -c "
import pymysql
try:
    conn = pymysql.connect(
        host='localhost',
        user='root',
        password='',
        charset='utf8mb4'
    )
    print('✅ MySQL: Connected (no password)')
    conn.close()
except Exception as e:
    try:
        conn = pymysql.connect(
            host='localhost',
            user='root',
            password='root',
            charset='utf8mb4'
        )
        print('✅ MySQL: Connected (password: root)')
        conn.close()
    except Exception as e2:
        print('❌ MySQL:', str(e))
        print('   Please check MySQL installation and credentials')
"

echo.
pause
goto menu

:show_structure
echo.
echo ========================================
echo Project Structure
echo ========================================
echo.

echo 📁 inventory_tracking_system/
echo ├── 📁 backend/
echo │   ├── 📄 app.py              (Main Flask application)
echo │   ├── 📄 simple_app.py       (Test version)
echo │   └── 📁 app/                (Application modules)
echo │       ├── 📁 models/         (Database models)
echo │       └── 📁 modules/        (Feature modules)
echo │           ├── 📁 user_management/
echo │           ├── 📁 inventory_management/
echo │           ├── 📁 rule_engine/
echo │           ├── 📁 expiry_detection/
echo │           ├── 📁 stock_optimization/
echo │           ├── 📁 alert_notification/
echo │           └── 📁 database_management/
echo ├── 📁 frontend/
echo │   ├── 📁 static/            (CSS, JS, images)
echo │   └── 📁 templates/         (HTML templates)
echo ├── 📁 database/
echo │   ├── 📁 schemas/           (Database schema)
echo │   └── 📁 scripts/           (Sample data)
echo ├── 📁 config/                (Configuration files)
echo ├── 📄 requirements.txt       (Python dependencies)
echo ├── 📄 setup.bat              (Setup script)
echo ├── 📄 debug.bat              (This script)
echo └── 📄 README.md              (Documentation)
echo.

echo 📊 System Status:
echo ✅ Project Structure: Complete
echo ✅ Backend Modules: 7 modules implemented
echo ✅ Database Schema: MySQL with 8 tables
echo ✅ Frontend: Responsive HTML/CSS/JS
echo ✅ Documentation: Comprehensive README
echo ⚠️  Database Setup: Requires MySQL installation
echo ⚠️  Full Testing: Requires MySQL connection
echo.

pause
goto menu

:end
echo.
echo Thank you for using Inventory Tracking System!
echo.
pause
