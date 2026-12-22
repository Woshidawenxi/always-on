@echo off
cd /d "%~dp0"
if exist .venv\Scripts\python.exe (
 .venv\Scripts\python.exe -IB -X utf8 install.py --desktop %*
) else (
 where py >nul 2>&1
 if errorlevel 1 (python -IB -X utf8 install.py --desktop %*) else (py -3 -IB -X utf8 install.py --desktop %*)
)
if errorlevel 1 pause
