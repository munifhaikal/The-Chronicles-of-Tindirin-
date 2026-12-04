@echo off
setlocal
cd /d "%~dp0"

if not exist ".venv\Scripts\python.exe" (
  echo Setting up Python virtual environment for Chronicles of Tindirin...
  where py >nul 2>nul
  if %errorlevel%==0 (
    py -3 -m venv .venv
  ) else (
    python -m venv .venv
  )
  if errorlevel 1 (
    echo Failed to create .venv. Please install Python 3.12+ and retry.
    pause
    exit /b 1
  )
  ".venv\Scripts\python.exe" -m pip install --upgrade pip
  ".venv\Scripts\python.exe" -m pip install -r requirements.txt
  if errorlevel 1 (
    echo Failed to install Python dependencies.
    pause
    exit /b 1
  )
)

if not exist "frontend\.output\public\index.html" (
  echo Building Nuxt static frontend...
  pushd frontend
  call npm install
  call npm run generate
  popd
)

echo Launching Chronicles of Tindirin...
".venv\Scripts\python.exe" launcher.py
if errorlevel 1 pause
