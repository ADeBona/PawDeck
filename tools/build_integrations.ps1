# Rebuild both optional plugins from this checkout on a Windows x64 build host.
$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$deps = Join-Path $root 'work\dependencies'
New-Item -ItemType Directory -Force -Path $deps | Out-Null
function Get-VerifiedDependency([string]$Url,[string]$File,[string]$Hash) {
    if (!(Test-Path -LiteralPath $File)) {
        Invoke-WebRequest -Uri $Url -OutFile $File
    }
    if ((Get-FileHash -LiteralPath $File -Algorithm SHA256).Hash -ne $Hash) {
        throw "Unexpected SHA-256 for $File"
    }
}

Get-VerifiedDependency 'https://download.eurotrucksimulator2.com/scs_sdk_1_17.zip' "$deps\scs.zip" '9bf8e893b669ddc153fa9ca71aec465eed2efce933dff4e106ecac28ce8a35c0'
Get-VerifiedDependency 'https://maven.fabricmc.net/net/fabricmc/fabric-loader/0.16.14/fabric-loader-0.16.14.jar' "$deps\loader.jar" '9ed7b7f4197153ad97d71b4b9cd9148989e8f0c600934b035ce45f3ef003efc0'
Expand-Archive -LiteralPath "$deps\scs.zip" -DestinationPath "$deps\scs" -Force
& "$root\integrations\minecraft\build.ps1" -Loader "$deps\loader.jar"
$plugin = "$root\integrations\ets2"
$vswhere = Join-Path ([Environment]::GetFolderPath('ProgramFilesX86')) 'Microsoft Visual Studio\Installer\vswhere.exe'
if (Test-Path -LiteralPath $vswhere) {
    $vs = & $vswhere -latest -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
}
if ($vs) {
    Import-Module "$vs\Common7\Tools\Microsoft.VisualStudio.DevShell.dll"
    Enter-VsDevShell -VsInstallPath $vs -SkipAutomaticLocation -DevCmdArguments '-arch=x64 -host_arch=x64'
    & cl.exe /nologo /LD /MT /O2 /std:c++17 "/I$deps\scs\include" "$plugin\PawDeckTelemetry.cpp" "/Fo$deps\telemetry.obj" "/Fe$plugin\PawDeckTelemetry.dll" /link "/IMPLIB:$deps\telemetry.lib"
    if ($LASTEXITCODE -ne 0) {throw 'MSVC plugin build failed'}
    $exports = (& dumpbin.exe /exports "$plugin\PawDeckTelemetry.dll") -join [Environment]::NewLine
    foreach ($symbol in 'scs_telemetry_init','scs_telemetry_shutdown') {
        if ($exports -notmatch ("\b"+$symbol+"\b")) { throw "Missing export $symbol" }
    }
} else {
    & "$plugin\build.ps1" -SdkInclude "$deps\scs\include"
}
Get-FileHash "$plugin\PawDeckTelemetry.dll","$root\integrations\minecraft\pawdeck.jar" -Algorithm SHA256
