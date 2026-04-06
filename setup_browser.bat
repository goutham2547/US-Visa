@echo off
echo ========================================
echo US Visa Slot Monitor - Browser Version Setup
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
python -m pip install requests beautifulsoup4 lxml selenium

if %errorlevel% neq 0 (
    echo ERROR: Failed to install packages
    pause
    exit /b 1
)

echo.
echo Installing ChromeDriver...
python -m pip install webdriver-manager

echo.
echo ========================================
echo Setup completed successfully!
echo ========================================
echo.
echo IMPORTANT: Make sure Google Chrome is installed
echo If Chrome is not installed, download from:
echo https://www.google.com/chrome/
echo.
echo NEXT STEPS:
echo 1. Edit config.json with your email settings
echo 2. Your login credentials are already saved
echo 3. For Gmail, generate an App Password at:
echo    https://myaccount.google.com/apppasswords
echo 4. Run: python visa_slot_monitor_browser.py
echo.
echo NOTE: A browser window will open for you to:
echo   - Login with your credentials
echo   - Solve the CAPTCHA manually
echo   - Then the script will automate the rest!
echo.
pause
