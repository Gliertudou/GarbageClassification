@echo off
setlocal enabledelayedexpansion
cd /d "%~dp0"

echo =============================================
echo   Garbage Classification System Launcher
echo =============================================
echo.

:: Check Python
echo [1/4] Checking Python...
where python >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Python not found. Please install Python 3.8+ and add to PATH.
    pause
    exit /b 1
)
python --version

:: Activate venv if exists
if exist "venv\Scripts\activate.bat" (
    call venv\Scripts\activate.bat
    echo Virtual environment activated.
)

:: Install Python dependencies
pip show flask >nul 2>&1
if %errorlevel% neq 0 (
    echo Installing Python dependencies...
    pip install -r backend\requirements.txt
)

:: Check model
echo [2/4] Checking model file...
if not exist "backend\models\best.pt" (
    echo [WARNING] Model file backend\models\best.pt not found!
)

:: Check Node.js
echo [3/4] Checking Node.js...
where node >nul 2>&1
if %errorlevel% neq 0 (
    echo [ERROR] Node.js not found. Please install Node.js 18+ and add to PATH.
    pause
    exit /b 1
)
node --version

:: Install npm dependencies
if not exist "frontend\node_modules" (
    echo Installing npm dependencies...
    cd frontend
    call npm install
    if %errorlevel% neq 0 (
        echo [ERROR] npm install failed. Check your Node.js installation.
        cd ..
        pause
        exit /b 1
    )
    cd ..
)

:: Start services
echo [4/4] Starting services...
start "Flask Backend" cmd /k "cd /d %~dp0backend && python app.py"
timeout /t 3 /nobreak >nul
start "Vite Frontend" cmd /k "cd /d %~dp0frontend && npm run dev"
timeout /t 5 /nobreak >nul

:: Open browser
start http://localhost:3000

echo.
echo =============================================
echo   Services started:
echo     Frontend: http://localhost:3000
echo     Backend : http://localhost:5000
echo =============================================
pause