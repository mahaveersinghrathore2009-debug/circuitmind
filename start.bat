@echo off
setlocal
cd /d "%~dp0"

echo.
echo  ==================================================
echo   CircuitMind AI - run from source (Windows)
echo  ==================================================
echo.

REM ---------- Python ----------
where py >nul 2>nul
if errorlevel 1 (
    echo  [ERROR] Python 3.11+ was not found.
    echo          Install it from https://www.python.org
    echo          and tick "Add to PATH" during setup.
    echo.
    pause
    exit /b 1
)

echo  [1/4] Installing backend dependencies...
py -m pip install -r requirements.txt --quiet
if errorlevel 1 goto :fail

REM ---------- Node ----------
where npm >nul 2>nul
if errorlevel 1 (
    echo  [ERROR] Node.js 20+ was not found.
    echo          Install it from https://nodejs.org
    echo.
    pause
    exit /b 1
)

echo  [2/4] Installing frontend dependencies...
pushd frontend
call npm install --no-audit --no-fund
if errorlevel 1 goto :fail

echo  [3/4] Building the UI...
call npm run build
if errorlevel 1 goto :fail
popd

echo  [4/4] Starting the server - your browser will open...
echo       Press Ctrl+C to stop it.
echo.
set "CIRCUITMIND_SERVE_WEB=1"
py backend\run_packaged.py
goto :eof

:fail
echo.
echo  [ERROR] Something went wrong. Scroll up to see what failed.
pause
exit /b 1
