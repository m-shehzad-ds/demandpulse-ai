@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
 echo Run Setup_DemandPulse.bat first.
 pause
 exit /b 1
)
set "PYTHONPATH=%CD%\src"
if not exist "runtime\demandpulse.sqlite" (
 ".venv\Scripts\python.exe" -m demandpulse.v2store
 if errorlevel 1 exit /b 1
)
echo Local API documentation: http://127.0.0.1:8000/docs
".venv\Scripts\python.exe" -m uvicorn demandpulse.api:app --host 127.0.0.1 --port 8000
pause
