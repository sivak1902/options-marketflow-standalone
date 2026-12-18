@echo off
setlocal
cd /d "%~dp0"
python run.py
if errorlevel 1 (
  echo.
  echo Could not start Options MarketFlow. Check Python and install requirements.txt.
  pause
)
