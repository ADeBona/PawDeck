@echo off
cd /d "%~dp0"
if not exist app\secrets.json (
 echo Run Start-PawDeck.bat first.
 pause
) else (
 powershell -NoProfile -Command "$pin=(Get-Content -Raw -LiteralPath 'app\secrets.json'|ConvertFrom-Json).pin; $port=(Get-Content -Raw -LiteralPath 'app\config.json'|ConvertFrom-Json).port; try {(New-Object Net.Sockets.TcpClient).Connect('127.0.0.1',$port); Start-Process ('http://127.0.0.1:'+$port+'/buttons#pin='+$pin)} catch {'Start PawDeck first.'; pause}"
)
