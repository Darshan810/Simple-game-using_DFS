@echo off
setlocal
cd /d "%~dp0"

echo ==================================================
echo   Shadow DFS - Dependency Setup
echo ==================================================
echo.

set "PY_CMD="
call :try_python python
if not defined PY_CMD call :try_python py -3
if not defined PY_CMD call :try_python python3
if not defined PY_CMD call :try_python py

if not defined PY_CMD (
    echo [ERROR] Python 3.10+ was not found on PATH.
    echo Please install Python 3.10+ from https://www.python.org/downloads/
    echo ^(Tip: check "Add python.exe to PATH" during installation.^)
    if /i not "%~1"=="--no-pause" pause
    exit /b 1
)

echo Using Python:
%PY_CMD% --version
echo.

%PY_CMD% -m pip --version >nul 2>&1
if errorlevel 1 (
    echo Bootstrapping pip...
    %PY_CMD% -m ensurepip --upgrade >nul 2>&1
)

if exist "requirements.txt" (
    echo Installing required library from requirements.txt...
    %PY_CMD% -m pip install -r requirements.txt
) else (
    echo Installing required library: pygame-ce^>=2.5.0...
    %PY_CMD% -m pip install "pygame-ce>=2.5.0"
)

if errorlevel 1 (
    echo.
    echo Retrying with --user install...
    if exist "requirements.txt" (
        %PY_CMD% -m pip install --user -r requirements.txt
    ) else (
        %PY_CMD% -m pip install --user "pygame-ce>=2.5.0"
    )
)

if errorlevel 1 (
    echo.
    echo [ERROR] Failed to install pygame-ce.
    if /i not "%~1"=="--no-pause" pause
    exit /b 1
)

echo.
%PY_CMD% -c "import pygame; print('Verified pygame-ce:', pygame.__version__)"
if errorlevel 1 (
    echo [ERROR] pygame verification failed.
    if /i not "%~1"=="--no-pause" pause
    exit /b 1
)

if not exist "src\main.py" (
    echo [ERROR] src\main.py not found. Please run setup.bat from the repository root.
    if /i not "%~1"=="--no-pause" pause
    exit /b 1
)

echo.
echo Setup complete! Start the game anytime with:
echo   %PY_CMD% src/main.py
echo.

if /i "%~1"=="--no-pause" exit /b 0

choice /C YN /N /M "Launch Shadow DFS now? [Y/N]: "
if errorlevel 2 exit /b 0
%PY_CMD% src/main.py
exit /b %errorlevel%

:try_python
%* -c "import sys; sys.exit(0 if sys.version_info >= (3, 10) else 1)" >nul 2>&1
if not errorlevel 1 set "PY_CMD=%*"
exit /b 0
