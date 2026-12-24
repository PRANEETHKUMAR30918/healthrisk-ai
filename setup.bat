@echo off
setlocal EnableDelayedExpansion
title HealthRisk AI — One-Click Setup
color 0A

echo.
echo  ==========================================================
echo    HealthRisk AI — Automated Setup Script
echo    Clinical Intelligence Platform
echo  ==========================================================
echo.
echo  This script installs dependencies and starts the app.
echo.
pause

echo.
echo [1/6] Checking Python installation...
python --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Python 3.11+ is required. Install it from https://www.python.org/downloads/
    pause
    exit /b 1
)
python --version

echo.
echo [2/6] Checking Node.js installation...
node --version >nul 2>&1
if %errorlevel% neq 0 (
    echo ERROR: Node.js LTS is required. Install it from https://nodejs.org/
    pause
    exit /b 1
)
node --version

echo.
echo [3/6] Setting up Backend...
cd /d "%~dp0backend"
if not exist "venv" (
    python -m venv venv
    if errorlevel 1 exit /b 1
)
call venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
if errorlevel 1 (
    echo ERROR: Backend dependency installation failed.
    pause
    exit /b 1
)

echo.
echo [4/6] Setting up local environment...
if not exist ".env" (
    for /f %%i in ('python -c "import secrets; print(secrets.token_hex(32))"') do set "GENERATED_SECRET=%%i"
    (
        echo DATABASE_URL=sqlite+aiosqlite:///./healthrisk.db
        echo SECRET_KEY=!GENERATED_SECRET!
        echo ALGORITHM=HS256
        echo ACCESS_TOKEN_EXPIRE_MINUTES=60
        echo RULES_DIR=app/rules
        echo UPLOAD_DIR=uploads
        echo MAX_FILE_SIZE_MB=20
        echo ENVIRONMENT=development
        echo DEBUG=true
    ) > .env
    echo Created a local .env file with a randomly generated signing key.
) else (
    echo Existing .env file found; leaving it unchanged.
)
if not exist "uploads" mkdir uploads

echo Running database migrations...
alembic upgrade head
if errorlevel 1 (
    echo ERROR: Database migration failed. Check the backend environment and database.
    pause
    exit /b 1
)

echo.
echo [5/6] Setting up Frontend...
cd /d "%~dp0frontend"
call npm install
if errorlevel 1 (
    echo ERROR: Frontend dependency installation failed.
    pause
    exit /b 1
)

echo.
echo [6/6] Starting application...
start "HealthRisk AI — Backend Server" cmd /k "cd /d %~dp0backend && call venv\Scripts\activate.bat && python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload"
timeout /t 3 /nobreak >nul
start "HealthRisk AI — Frontend Server" cmd /k "cd /d %~dp0frontend && npm run dev"
timeout /t 4 /nobreak >nul
start http://localhost:5173

echo.
echo HealthRisk AI is starting at http://localhost:5173
echo Public registration creates patient accounts only.
echo Provision staff accounts separately using backend/scripts/provision_staff_user.py.
echo Close both server windows to stop the application.
pause
