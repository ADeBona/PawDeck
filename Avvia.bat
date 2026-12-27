@echo off
setlocal
cd /d "%~dp0"
title TIMO Deck
if not exist ".venv\Scripts\python.exe" (
  py -3.14 -m venv .venv 2>nul || py -3.13 -m venv .venv 2>nul || python -m venv .venv || goto failed
)
if not exist ".venv\ready-v1.txt" (
  .venv\Scripts\python.exe -m pip install --disable-pip-version-check -r requirements.txt || goto failed
  .venv\Scripts\python.exe tools\icons.py
  echo ok> ".venv\ready-v1.txt"
)
echo Per il primo abbinamento apri Mostra-PIN.bat mentre il server e' in esecuzione.
.venv\Scripts\python.exe app\server.py
pause
exit /b
:failed
echo Verifica Python 3.13 o 3.14 a 64 bit e la connessione per l'installazione.
pause
exit /b 1
