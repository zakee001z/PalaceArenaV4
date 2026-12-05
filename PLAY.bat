@echo off
cd /d "%~dp0"
python launch.py
if errorlevel 1 (
 echo.
 echo Could not start. Read README.md for setup instructions.
 pause
)
