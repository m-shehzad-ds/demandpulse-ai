@echo off
setlocal
cd /d "%~dp0"
if not exist ".venv\Scripts\python.exe" (
 echo Run Setup_DemandPulse.bat first.
 pause
 exit /b 1
)
set "PYTHONPATH=%CD%\src"
set "PORT=%~1"
if "%PORT%"=="" set "PORT=8501"
if not exist "runtime\demandpulse.sqlite" (
 ".venv\Scripts\python.exe" -m demandpulse.v2store
 if errorlevel 1 exit /b 1
)
echo Open http://127.0.0.1:%PORT% in your browser.
".venv\Scripts\python.exe" -m streamlit run dashboard/app.py --server.address 127.0.0.1 --server.port %PORT%
if errorlevel 1 echo If port is occupied, run Start_DemandPulse.bat 8502 in Command Prompt.
pause
