@echo off
setlocal
cd /d "%~dp0"
echo ================================================
echo Hotel Management System - Windows setup
echo ================================================
where py >nul 2>nul
if errorlevel 1 (
  echo ERROR: Python Launcher was not found.
  echo Install Python 3.12 or 3.13 from https://www.python.org/downloads/windows/
  echo During installation, enable the Python Launcher and Add Python to PATH.
  pause
  exit /b 1
)
if not exist ".venv\Scripts\python.exe" (
  echo Creating virtual environment using your installed Python...
  py -3 -m venv .venv
  if errorlevel 1 goto failed
)
if not exist ".env" (
  copy ".env.sqlite.example" ".env" >nul
  echo Created .env using the SQLite demo settings.
)
echo Installing Python packages...
".venv\Scripts\python.exe" -m pip install --upgrade pip
if errorlevel 1 goto failed
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed
echo Preparing database and demonstration rooms...
".venv\Scripts\python.exe" manage.py init-db
if errorlevel 1 goto failed
".venv\Scripts\python.exe" manage.py seed-rooms
if errorlevel 1 goto failed
echo Creating administrator account (if it does not already exist)...
".venv\Scripts\python.exe" manage.py create-admin
if errorlevel 1 echo NOTE: An administrator may already exist. You can continue.
echo.
echo Setup finished. Read START_HERE_WINDOWS.md for login details and next steps.
echo Run the website with run_windows.bat
pause
exit /b 0
:failed
echo.
echo Setup stopped because a command failed. Check the error above and START_HERE_WINDOWS.md.
pause
exit /b 1
