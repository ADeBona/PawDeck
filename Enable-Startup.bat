@echo off
cd /d "%~dp0"
if not exist ".venv\ready-v2.txt" (
    echo Run Start-PawDeck.bat first.
    pause
    exit /b 1
)
set "DECK_DIR=%~dp0"
powershell -NoProfile -Command "$s = (New-Object -ComObject WScript.Shell).CreateShortcut([Environment]::GetFolderPath('Startup') + '\PawDeck.lnk'); $s.TargetPath = $env:DECK_DIR + '.venv\Scripts\pythonw.exe'; $s.Arguments = 'app\server.py'; $s.WorkingDirectory = $env:DECK_DIR; $s.Save()"
echo Startup enabled. To turn it off, remove PawDeck from shell:startup.
pause
