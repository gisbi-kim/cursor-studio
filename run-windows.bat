@echo off
setlocal
cd /d "%~dp0" || exit /b 1
if not exist ".venv\Scripts\python.exe" (
    where py.exe >nul 2>&1
    if errorlevel 1 (
        python -m venv .venv || goto failed
    ) else (
        py -3 -m venv .venv || goto failed
    )
)
".venv\Scripts\python.exe" -m pip install --disable-pip-version-check --only-binary=:all: -r requirements-windows.txt || goto failed
".venv\Scripts\python.exe" windows_app.py || goto failed
exit /b 0

:failed
echo Cursor Studio could not start. Check the messages above and use 64-bit Python 3.13.
pause
exit /b 1
