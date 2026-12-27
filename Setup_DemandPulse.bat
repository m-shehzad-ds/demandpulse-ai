@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
    py -3.12 -m venv .venv
    if errorlevel 1 goto :fail
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto :fail
set "PYTHONPATH=%CD%\src"
".venv\Scripts\python.exe" -m demandpulse.v2store
if errorlevel 1 goto :fail
echo.
echo Setup complete. Run Start_DemandPulse.bat
pause
exit /b 0
:fail
echo Setup did not complete. See the preceding error. Install Python 3.12 and try again.
pause
exit /b 1
