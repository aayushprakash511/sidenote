@echo off
cd /d "%~dp0"
if exist ".venv\Scripts\python.exe" (
  ".venv\Scripts\python.exe" -c "import PySide6" >nul 2>&1
  if not errorlevel 1 goto launch
)
echo First run: install the Python dependencies into a local virtual environment.
choice /M "Continue"
if errorlevel 2 exit /b 0
if not exist ".venv\Scripts\python.exe" (
  py -m venv .venv
  if errorlevel 1 goto failed
)
".venv\Scripts\python.exe" -m pip install -r requirements.txt
if errorlevel 1 goto failed
:launch
start "" ".venv\Scripts\pythonw.exe" -m sidenote
exit /b 0
:failed
echo Setup failed. Check that Python 3.10-3.13 is installed, then try again.
pause
exit /b 1
