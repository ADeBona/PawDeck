param([Parameter(Mandatory=$true)][string]$SdkInclude)
$ErrorActionPreference='Stop'
zig cc -target x86_64-windows-gnu -shared -std=c++17 -Os -s -fno-exceptions -fno-rtti -nostdlib++ -I $SdkInclude "$PSScriptRoot/PawDeckTelemetry.cpp" -lkernel32 -o "$PSScriptRoot/PawDeckTelemetry.dll"
if ($LASTEXITCODE -ne 0){throw 'Plugin build failed'}
