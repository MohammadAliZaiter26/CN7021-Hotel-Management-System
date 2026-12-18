@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
  echo Please run setup_windows.bat first.
  pause
  exit /b 1
)
if not exist ".env" (
  echo Missing .env. Please run setup_windows.bat first.
  pause
  exit /b 1
)
echo Starting Hotel Management System...
echo Keep this window open while using the website.
echo Open http://127.0.0.1:5000 in your browser.
".venv\Scripts\python.exe" run.py
pause
