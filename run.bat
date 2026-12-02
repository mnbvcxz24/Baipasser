
@echo off
setlocal
cd /d "%~dp0"

where py >nul 2>nul
if %errorlevel%==0 (
    set "PYTHON=py -3"
    goto :install
)

where python >nul 2>nul
if %errorlevel%==0 (
    set "PYTHON=python"
    goto :install
)

echo Python 3 was not found. Install Python 3.10 or newer.
pause
exit /b 1

:install
echo Installing required dependencies...
%PYTHON% -m pip install -r requirements.txt

if errorlevel 1 (
    echo.
    echo Dependency installation failed.
    pause
    exit /b 1
)

echo.
echo Starting Universal Link Resolver...
%PYTHON% main.py %*

pause
