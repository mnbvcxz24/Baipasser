@echo off
setlocal
cd /d "%~dp0"

where py >nul 2>nul
if %errorlevel%==0 (
    py -3 main.py %*
    goto :end
)

where python >nul 2>nul
if %errorlevel%==0 (
    python main.py %*
    goto :end
)

echo Python 3 was not found. Install Python 3.10 or newer and try again.

:end
if not "%errorlevel%"=="0" pause
endlocal
