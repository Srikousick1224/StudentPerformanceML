@echo off
REM One-time setup: install libraries and train the models
cd /d "%~dp0"
echo Installing required Python libraries...
python -m pip install -r requirements.txt
echo.
echo Training models (takes 1-3 minutes)...
python run_all.py
echo.
echo Setup complete. Double-click run_app.bat to open the web app.
pause
