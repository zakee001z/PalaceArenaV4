@echo off
cd /d "%~dp0"
python -m pip install --upgrade --target vendor -r requirements.txt
pause
