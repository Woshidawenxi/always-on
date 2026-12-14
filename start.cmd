@echo off
cd /d "%~dp0"
python -B -X utf8 -m always_on serve --open
