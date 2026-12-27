@echo off
cd /d "%~dp0"
if not exist app\secrets.json (
 echo Esegui prima Avvia.bat.
) else (
 powershell -NoProfile -Command "(Get-Content -Raw -LiteralPath 'app\secrets.json'|ConvertFrom-Json).pin"
)
pause
