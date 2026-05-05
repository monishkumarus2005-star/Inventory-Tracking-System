@echo off
REM Inventory Tracking System - Windows Setup Script
REM This script sets up the complete system on Windows

echo ========================================
echo Inventory Tracking System Setup
echo ========================================
echo.

REM Check if Python is installed
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python 3.8+ from https://python.org
    pause
    exit /b 1
)

echo Python found. Checking version...
for /f "tokens=2" %%i in ('python --version 2^>^&1') do set PYTHON_VERSION=%%i
echo Python version: %PYTHON_VERSION%

REM Check if MySQL is available
mysql --version >nul 2>&1
if %errorlevel% neq 0 (
    echo WARNING: MySQL command line client not found in PATH
    echo Please ensure MySQL is installed and accessible
    echo You may need to add MySQL bin directory to PATH
    echo.
    echo Typical MySQL paths:
    echo - C:\Program Files\MySQL\MySQL Server 8.0\bin
    echo - C:\Program Files\MySQL\MySQL Server 5.7\bin
    echo.
    set /p CONTINUE="Continue anyway? (y/n): "
    if /i not "%CONTINUE%"=="y" exit /b 1
)

echo.
echo Setting up virtual environment...
if not exist "venv" (
    python -m venv venv
    echo Virtual environment created.
) else (
    echo Virtual environment already exists.
)

echo.
echo Activating virtual environment...
call venv\Scripts\activate.bat

echo.
echo Installing Python dependencies...
pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo ERROR: Failed to install dependencies
    pause
    exit /b 1
)

echo.
echo Dependencies installed successfully.

REM Database setup
echo.
echo ========================================
echo Database Setup
echo ========================================
echo.
echo Please ensure MySQL server is running.
echo You will need to provide MySQL root password.

set /p DB_PASSWORD="Enter MySQL root password (leave empty if no password): "

echo.
echo Testing database connection...
python -c "
import pymysql
try:
    conn = pymysql.connect(
        host='localhost',
        user='root',
        password='%DB_PASSWORD%',
        charset='utf8mb4'
    )
    print('Database connection successful!')
    conn.close()
except Exception as e:
    print(f'Database connection failed: {e}')
    exit(1)
"

if %errorlevel% neq 0 (
    echo ERROR: Cannot connect to MySQL database
    echo Please check:
    echo 1. MySQL server is running
    echo 2. Root password is correct
    echo 3. MySQL is accessible from command line
    pause
    exit /b 1
)

echo.
echo Creating database and schema...
mysql -u root -p%DB_PASSWORD% < database\schemas\schema.sql
if %errorlevel% neq 0 (
    echo ERROR: Failed to create database schema
    pause
    exit /b 1
)

echo.
echo Loading sample data...
mysql -u root -p%DB_PASSWORD% inventory_tracking < database\scripts\sample_data.sql
if %errorlevel% neq 0 (
    echo WARNING: Failed to load sample data (database may still work)
)

echo.
echo Updating configuration...
REM Create config file with database password
echo # Database Configuration > config\config_temp.py
echo DB_HOST = 'localhost' >> config\config_temp.py
echo DB_PORT = 3306 >> config\config_temp.py
echo DB_USER = 'root' >> config\config_temp.py
echo DB_PASSWORD = '%DB_PASSWORD%' >> config\config_temp.py
echo DB_NAME = 'inventory_tracking' >> config\config_temp.py
echo. >> config\config_temp.py

REM Append the rest of the config
type config\config.py >> config\config_temp.py
move /y config\config_temp.py config\config.py >nul

echo.
echo ========================================
echo Setup Complete!
echo ========================================
echo.
echo The system has been successfully installed and configured.
echo.
echo Default Login Credentials:
echo   Username: admin
echo   Password: admin123
echo.
echo To start the application:
echo   1. Activate virtual environment: venv\Scripts\activate
echo   2. Run the application: cd backend && python app.py
echo   3. Open browser: http://localhost:5000
echo.
echo Press any key to start the application now...
pause >nul

cd backend
python app.py
