@echo off
setlocal
cd /d "%~dp0"
title PawDeck
if not exist ".venv\Scripts\python.exe" (
  py -3.14 -m venv .venv 2>nul || py -3.13 -m venv .venv 2>nul || python -m venv .venv || goto failed
)
for /f %%I in ('powershell -NoProfile -Command "(Get-FileHash -LiteralPath 'requirements.txt').Hash"') do set "REQ=%%I"
if not defined REQ goto failed
findstr /x /c:"%REQ%" ".venv\dependencies.sha256" >nul 2>nul || (
  .venv\Scripts\python.exe -m pip install --disable-pip-version-check -r requirements.txt || goto failed
  .venv\Scripts\python.exe -m pip check || goto failed
  >".venv\dependencies.sha256" echo %REQ%
)
start "" ".venv\Scripts\pythonw.exe" "app\tray.py"
exit /b
:failed
echo Check your connection and install 64-bit Python 3.13 or 3.14.
pause
exit /b 1
