@echo off
cd /d "%~dp0"
if not exist .venv\Scripts\python.exe (
  echo Follow README.md to install the project first.
  pause
  exit /b 1
)
.venv\Scripts\python.exe -m scripts.launch --demo
pause
