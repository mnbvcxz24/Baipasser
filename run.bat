@echo off
setlocal EnableExtensions
title Baipasser
cd /d "%~dp0"
color 0B
mode con: cols=88 lines=30 >nul 2>nul

if not "%~1"=="" goto :run

:menu
cls
echo.
echo  ============================================================================
echo.
echo    BAIPASSER
echo    Public redirect inspection ^| Manual checkpoint handoff
echo.
echo  ============================================================================
echo.
echo       [1]  Resolve a link
echo       [2]  About this tool
echo       [3]  Exit
echo.
echo  ----------------------------------------------------------------------------
set "choice="
set /p "choice=   Select an option: "

if "%choice%"=="1" goto :run
if "%choice%"=="2" goto :about
if "%choice%"=="3" goto :end
goto :menu

:about
cls
echo.
echo  BAIPASSER
echo.
echo  - Follows ordinary public HTTP redirects.
echo  - Detects supported link providers.
echo  - Opens provider checkpoints for you to complete manually.
echo  - Accepts the destination URL so normal redirects can continue.
echo.
echo  This tool does not automate ads, offers, CAPTCHA, key checkpoints,
echo  private tokens, or access-control bypasses.
echo.
pause
goto :menu

:run
where py >nul 2>nul
if not errorlevel 1 (
    set "PYTHON=py -3"
    goto :dependencies
)
where python >nul 2>nul
if not errorlevel 1 (
    set "PYTHON=python"
    goto :dependencies
)
echo.
echo  [ERROR] Python 3 was not found. Install Python 3.10 or newer.
pause
exit /b 1

:dependencies
echo.
echo  [1/3] Checking Python dependencies...
%PYTHON% -m pip install -r requirements.txt
if errorlevel 1 (
    echo.
    echo  [ERROR] Dependency installation failed.
    pause
    exit /b 1
)

echo.
echo  [2/3] Checking Chromium for browser-based redirect inspection...
%PYTHON% -m playwright install chromium
if errorlevel 1 (
    echo.
    echo  [ERROR] Chromium setup failed. Check your internet connection and retry.
    pause
    exit /b 1
)

echo.
echo  [3/3] Launching resolver...
echo  ----------------------------------------------------------------------------
%PYTHON% main.py %*
echo.
echo  ----------------------------------------------------------------------------
echo  Resolver session ended.
pause
if "%~1"=="" goto :menu
exit /b

:end
endlocal
