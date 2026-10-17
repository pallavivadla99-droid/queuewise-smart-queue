@echo off
cd /d "%~dp0"
echo.
echo Starting QueueWise Nellore - Updated Build
echo This version uses http://127.0.0.1:5001
echo Keep this window open while using QueueWise.
echo.
python -m pip install -r requirements.txt
python app.py
pause
