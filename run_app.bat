@echo off
REM Start the EduPredict web app (opens http://localhost:8501 in your browser)
cd /d "%~dp0"
python -m streamlit run app.py
pause
