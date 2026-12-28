@echo off
cd /d "%~dp0"
if not exist app\secrets.json (
 echo Run Start-PawDeck.bat first.
) else (
 powershell -NoProfile -Command "'PIN  '+(Get-Content -Raw -LiteralPath 'app\secrets.json'|ConvertFrom-Json).pin; $port=(Get-Content -Raw -LiteralPath 'app\config.json'|ConvertFrom-Json).port; try {(New-Object Net.Sockets.TcpClient).Connect('127.0.0.1',$port); Start-Process ('http://127.0.0.1:'+$port+'/connect')} catch {'Start PawDeck to see the address and the QR code.'}"
)
pause
