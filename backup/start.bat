@echo off
REM One-click setup and run for Windows (double-click or run from cmd)
cd /d "%~dp0"
if not exist .venv (
  python -m venv .venv || goto :fail
)
call .venv\Scripts\activate.bat
python -m pip install -r requirements.txt || goto :fail
echo.
echo Starting Aura Wealth at http://127.0.0.1:5000
python run.py
goto :eof
:fail
echo.
echo Setup failed. Make sure Python 3.9+ is installed and added to PATH.
pause
