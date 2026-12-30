@echo off
cd /d "%~dp0"
set PY=py
where py >nul 2>nul || set PY=python
if not exist .venv\Scripts\python.exe %PY% -m venv .venv
if not exist .venv\Scripts\python.exe goto :nopython
.venv\Scripts\python.exe -m pip install -q -r requirements.txt
if errorlevel 1 goto :noinstall
if not exist .env copy .env.example .env >nul
.venv\Scripts\python.exe app.py
pause
exit /b
:nopython
echo Python was not found. Install Python 3.10 or newer from python.org and tick "Add to PATH".
pause
exit /b 1
:noinstall
echo Could not install the packages. Check your internet connection and run this again.
pause
exit /b 1
