@echo off
rem Aliyun DNS Updater - Windows Batch File

echo [%date% %time%] Starting Aliyun DNS Update...
echo.

cd /d "%~dp0"

if not exist "venv\" (
    echo Virtual environment not found. Please run setup first.
    pause
    exit /b 1
)

.\venv\Scripts\python.exe src\main.py --env-file user.env

if %ERRORLEVEL% EQU 0 (
    echo.
    echo [%date% %time%] DNS update completed successfully.
) else (
    echo.
    echo [%date% %time%] DNS update failed with error code: %ERRORLEVEL%
)

rem Uncomment the next line if you want the window to stay open
rem pause
