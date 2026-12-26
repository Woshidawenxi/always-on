@echo off
setlocal
cd /d "%~dp0.."
set "PY=python"
if exist ".venv\Scripts\python.exe" set "PY=.venv\Scripts\python.exe"
"%PY%" -IB -X utf8 tools\check_recovery.py
set "RC=%ERRORLEVEL%"
pause
exit /b %RC%
