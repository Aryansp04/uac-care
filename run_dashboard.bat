@echo off
echo ========================================================
echo   UAC System Capacity & Care Load Analytics Dashboard
echo ========================================================
echo Starting Streamlit Application...
cd /d "%~dp0"
python -m streamlit run app.py
pause
