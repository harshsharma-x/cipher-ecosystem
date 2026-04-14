@echo off
REM CIPHER Desktop Installer for Windows

setlocal enabledelayedexpansion

echo.
echo ==========================================
echo CIPHER - Desktop Installer (Phase 1)
echo ==========================================
echo.

REM Check Python version
for /f "tokens=2" %%i in ('python --version 2^>^&1') do set PYTHON_VERSION=%%i

echo Python version: !PYTHON_VERSION!

REM Create virtual environment
if not exist "venv" (
    echo Creating virtual environment...
    python -m venv venv
    echo OK - Virtual environment created
) else (
    echo OK - Virtual environment already exists
)

REM Activate virtual environment
call venv\Scripts\activate.bat
echo OK - Virtual environment activated
echo.

REM Install dependencies
echo Installing dependencies...
python -m pip install --upgrade pip setuptools wheel
pip install -r requirements.txt
echo OK - Dependencies installed
echo.

REM Setup configuration
if not exist ".env" (
    echo Creating .env file...
    copy .env.example .env
    echo WARNING - Please edit .env and add your API keys:
    echo   - ANTHROPIC_API_KEY (get from https://console.anthropic.com)
    echo.
) else (
    echo OK - .env file already exists
)

REM Create data directories
if not exist "data\chroma" mkdir data\chroma
if not exist "logs" mkdir logs
echo OK - Data and log directories created
echo.

echo ==========================================
echo OK - CIPHER installation complete!
echo ==========================================
echo.
echo To run CIPHER:
echo   1. Activate venv: venv\Scripts\activate.bat
echo   2. Start interactive mode: python cipher.py
echo   3. Or run a single command: python cipher.py --command "your command"
echo.

endlocal
