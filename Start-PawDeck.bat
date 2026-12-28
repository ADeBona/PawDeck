@echo off
setlocal
cd /d "%~dp0"
title PawDeck
if not exist ".venv\Scripts\python.exe" (
  py -3.14 -m venv .venv 2>nul || py -3.13 -m venv .venv 2>nul || python -m venv .venv || goto failed
)
if not exist ".venv\ready-v2.txt" (
  .venv\Scripts\python.exe -m pip install --disable-pip-version-check -r requirements.txt || goto failed
  .venv\Scripts\python.exe tools\icons.py
  echo ok> ".venv\ready-v2.txt"
)
echo Run Show-PIN.bat after PawDeck starts to see the QR code and the PIN for your tablet.
.venv\Scripts\python.exe app\server.py
pause
exit /b
:failed
echo Check your connection and install 64-bit Python 3.13 or 3.14.
pause
exit /b 1
