@echo off
cd /d "%~dp0"
if not exist venv\Scripts\python.exe python -m venv venv
if exist wheels (venv\Scripts\python -m pip install --no-index --find-links=wheels -r requirements.txt) else (venv\Scripts\python -m pip install -r requirements.txt)
if errorlevel 1 (echo Install failed. Check the internet connection and Python 3.8. & pause & exit /b 1)
venv\Scripts\python seed.py
start "" http://eventsync.localhost:5000/
venv\Scripts\python app.py
pause
