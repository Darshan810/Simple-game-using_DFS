@echo off
setlocal
cd /d "%~dp0"

set "PY_CMD="
call :try_python python
if not defined PY_CMD call :try_python py -3
if not defined PY_CMD call :try_python python3
if not defined PY_CMD call :try_python py

if not defined PY_CMD (
    echo [ERROR] Python 3.10+ was not found on PATH.
    echo Please install Python 3.10+ from https://www.python.org/downloads/
    pause
    exit /b 1
)

%PY_CMD% -c "import pygame" >nul 2>&1
if errorlevel 1 (
    echo pygame-ce not found. Running setup.bat first...
    call "%~dp0setup.bat" --no-pause
    if errorlevel 1 (
        pause
        exit /b 1
    )
)

%PY_CMD% src\main.py
if errorlevel 1 (
    echo.
    echo [ERROR] Game exited with an error.
    pause
    exit /b 1
)
exit /b 0

:try_python
%* -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1
if not errorlevel 1 set "PY_CMD=%*"
exit /b 0
