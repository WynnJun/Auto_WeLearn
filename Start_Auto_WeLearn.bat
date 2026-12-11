@echo off
setlocal
chcp 65001 >nul
set "PYTHONUTF8=1"
set "PYTHONIOENCODING=utf-8"
cd /d "%~dp0"

set "VENV_PY=%~dp0.venv\Scripts\python.exe"
set "VENV_PYW=%~dp0.venv\Scripts\pythonw.exe"

if not exist "%VENV_PY%" (
    echo [Auto_WeLearn] Creating virtual environment...
    where python >nul 2>&1
    if errorlevel 1 (
        echo [Auto_WeLearn] Python was not found.
        echo Install Python 3.12 or newer, then try again.
        pause
        exit /b 1
    )
    python -m venv "%~dp0.venv"
    if errorlevel 1 goto :error
)

"%VENV_PY%" -c "import PyQt5, requests" >nul 2>&1
if errorlevel 1 (
    echo [Auto_WeLearn] Installing dependencies...
    "%VENV_PY%" -m pip install -r "%~dp0requirements.txt"
    if errorlevel 1 goto :error
)

start "" "%VENV_PYW%" "%~dp0main.py"
echo.
echo [Auto_WeLearn] Program started.
echo Account data: %APPDATA%\Auto_WeLearn\accounts.json
echo Log file:    %APPDATA%\Auto_WeLearn\logs\Auto_WeLearn.log
echo Type exit and press Enter to close this command window.
echo.
"%ComSpec%" /k
exit /b 0

:error
echo.
echo [Auto_WeLearn] Startup failed. Check the error above.
pause
exit /b 1
