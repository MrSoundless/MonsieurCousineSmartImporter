@echo off
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" "app\server.py"
) else if exist "runtime\python.exe" (
  "runtime\python.exe" "app\server.py"
) else (
  echo Set up Python using README.md, then run START.cmd again.
  pause
  exit /b 1
)
if errorlevel 1 pause
