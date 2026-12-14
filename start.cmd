@echo off
cd /d "%~dp0"
python -B -X utf8 install.py %*
if errorlevel 1 pause
