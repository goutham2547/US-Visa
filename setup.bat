@echo off
echo ========================================
echo US Visa Slot Monitor - Setup
echo ========================================
echo.

echo Checking Python installation...
python --version
if %errorlevel% neq 0 (
    echo ERROR: Python is not installed or not in PATH
    echo Please install Python from https://www.python.org/downloads/
    pause
    exit /b 1
)
echo.

echo Installing required packages...
python -m pip install --upgrade pip
python -m pip install -r requirements.txt

if %errorlevel% neq 0 (
    echo ERROR: Failed to install packages
    pause
    exit /b 1
)

echo.
echo ========================================
echo Setup completed successfully!
echo ========================================
echo.
echo NEXT STEPS:
echo 1. Edit config.json with your email settings
echo 2. For Gmail, generate an App Password at:
echo    https://myaccount.google.com/apppasswords
echo 3. Run: python visa_slot_monitor.py
echo.
pause
