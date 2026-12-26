@echo off
setlocal
cd /d "%~dp0"
python -B choose_models.py
if errorlevel 1 pause
