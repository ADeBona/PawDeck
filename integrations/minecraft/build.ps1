param([Parameter(Mandatory=$true)][string]$Loader, [string]$JdkBin="")
$ErrorActionPreference='Stop'
$classes=Join-Path $PSScriptRoot 'build'
New-Item $classes -ItemType Directory -Force | Out-Null
$compiler=if($JdkBin){Join-Path $JdkBin 'javac.exe'}else{'javac.exe'}
$archiver=if($JdkBin){Join-Path $JdkBin 'jar.exe'}else{'jar.exe'}
& $compiler --release 17 -proc:none -encoding UTF-8 -cp $Loader -d $classes "$PSScriptRoot/src/TimoClient.java"
if ($LASTEXITCODE -ne 0){throw 'Errore javac'}
& $archiver --create --file "$PSScriptRoot/timodeck.jar" -C $classes deck/timo/TimoClient.class -C $PSScriptRoot fabric.mod.json
if ($LASTEXITCODE -ne 0){throw 'Errore jar'}
