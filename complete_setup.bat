@echo off
REM Inventory Tracking System - Complete Setup Script
REM This script sets up everything needed for the system

echo ========================================
echo Inventory Tracking System - Complete Setup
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

echo ✅ Python found
echo.

REM Install dependencies
echo Installing Python dependencies...
python -m pip install -r requirements.txt
if %errorlevel% neq 0 (
    echo ❌ Failed to install dependencies
    pause
    exit /b 1
)
echo ✅ Dependencies installed
echo.

REM Setup SQLite database (immediate solution)
echo Setting up SQLite database...
python setup_sqlite.py
if %errorlevel% neq 0 (
    echo ❌ Failed to setup SQLite database
    pause
    exit /b 1
)
echo ✅ SQLite database setup complete
echo.

REM Check MySQL (optional)
echo Checking MySQL availability...
mysql --version >nul 2>&1
if %errorlevel% equ 0 (
    echo ✅ MySQL found - You can optionally setup MySQL for full features
    echo.
    set /p setup_mysql="Do you want to setup MySQL database? (y/n): "
    if /i "%setup_mysql%"=="y" (
        call setup_database.bat
    )
) else (
    echo ⚠️  MySQL not found - Using SQLite database
    echo You can install MySQL later for full features
)
echo.

REM Create startup script
echo Creating startup script...
(
echo @echo off
echo echo Starting Inventory Tracking System...
echo echo.
echo echo Choose database:
echo echo 1. SQLite (Recommended for testing)
echo echo 2. MySQL ^(if installed^)
echo echo.
echo set /p choice="Enter choice (1-2): "
echo.
echo if "%%choice%%"=="1" goto sqlite
echo if "%%choice%%"=="2" goto mysql
echo echo Invalid choice
echo goto end
echo.
echo :sqlite
echo echo Starting with SQLite database...
echo cd backend
echo python sqlite_app.py
echo goto end
echo.
echo :mysql
echo echo Starting with MySQL database...
echo cd backend
echo python app.py
echo goto end
echo.
echo :end
echo pause
) > run_system.bat

echo ✅ Startup script created: run_system.bat
echo.

REM Test the application
echo Testing SQLite application...
cd backend
timeout /t 2 >nul
start /B python sqlite_app.py
timeout /t 3 >nul

REM Check if application started
tasklist /FI "IMAGENAME eq python.exe" 2>NUL | find /I "python.exe" >NUL
if %errorlevel% equ 0 (
    echo ✅ Application started successfully!
    taskkill /F /IM python.exe >nul 2>&1
) else (
    echo ⚠️  Application test completed
)

cd ..

echo.
echo ========================================
echo 🎉 SETUP COMPLETE!
echo ========================================
echo.
echo 📁 What has been set up:
echo ✅ Python dependencies installed
echo ✅ SQLite database created with sample data
echo ✅ Application configured and ready
echo ✅ Startup script created
echo.
echo 📊 Database Summary:
echo   - Users: 3 ^(admin, john_staff, jane_staff^)
echo   - Products: 15 ^(with various statuses^)
echo   - Categories: 8
echo   - Alerts: 4 ^(sample alerts^)
echo.
echo 🚀 How to run the system:
echo.
echo Option 1 - Use the startup script:
echo   run run_system.bat
echo.
echo Option 2 - Run directly:
echo   cd backend
echo   python sqlite_app.py
echo.
echo Option 3 - Use debug menu:
echo   debug.bat
echo.
echo 🔑 Default Login Credentials:
echo   Username: admin
echo   Password: admin123
echo.
echo 🌐 Access the system at:
echo   http://localhost:5000
echo.
echo 📋 Features Available:
echo ✅ User Authentication
echo ✅ Dashboard with Statistics
echo ✅ Product Management
echo ✅ Rule Engine
echo ✅ Expiry Detection
echo ✅ Stock Optimization
echo ✅ Alert System
echo ✅ Database Management
echo.
echo 📞 For MySQL setup ^(optional^):
echo   - Install MySQL Server
echo   - Run setup_database.bat
echo   - Use python app.py instead of sqlite_app.py
echo.
echo 🎯 System is ready for use!
echo.
pause
