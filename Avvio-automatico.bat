@echo off
cd /d "%~dp0"
if not exist ".venv\ready-v1.txt" (
    echo Prima esegui Avvia.bat.
    pause
    exit /b 1
)
set "DECK_DIR=%~dp0"
powershell -NoProfile -Command "$s = (New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Startup') + '\TIMO Deck.lnk'); $s.TargetPath = $env:DECK_DIR + '.venv\Scripts\pythonw.exe'; $s.Arguments = 'app\server.py'; $s.WorkingDirectory = $env:DECK_DIR; $s.Save()"
echo Avvio automatico impostato. Per disattivarlo elimina TIMO Deck da shell:startup.
pause
