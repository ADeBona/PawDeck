@echo off
cd /d "%~dp0"
if not exist app\secrets.json (
 echo Run Start-PawDeck.bat first.
) else (
 powershell -NoProfile -Command "(Get-Content -Raw -LiteralPath 'app\secrets.json'|ConvertFrom-Json).pin"
)
pause
