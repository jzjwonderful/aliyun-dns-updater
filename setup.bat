@echo off
rem Setup script for Aliyun DNS Updater

echo Setting up Aliyun DNS Updater...
echo.

rem Check if Python is installed
python --version >nul 2>&1
if %ERRORLEVEL% NEQ 0 (
    echo Error: Python is not installed or not in PATH.
    echo Please install Python 3.8 or higher from https://www.python.org/
    pause
    exit /b 1
)

echo Creating virtual environment...
python -m venv venv

if not exist "venv\" (
    echo Failed to create virtual environment.
    pause
    exit /b 1
)

echo.
echo Activating virtual environment...
call .\venv\Scripts\activate.bat

echo.
echo Installing dependencies...
pip install -r requirements.txt

if %ERRORLEVEL% NEQ 0 (
    echo Failed to install dependencies.
    pause
    exit /b 1
)

echo.
echo Setup completed successfully!
echo.

if not exist "user.env" (
    if exist "env.example" (
        echo Creating user.env from env.example...
        copy env.example user.env
        echo.
        echo IMPORTANT: Please edit user.env and add your Aliyun credentials!
    )
)

echo You can now run the updater using:
echo   update_dns.bat
echo or
echo   python src\main.py
echo.

pause
