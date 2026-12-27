param([Parameter(Mandatory=$true)][string]$Loader, [string]$JdkBin="")
$ErrorActionPreference='Stop'
$classes=Join-Path $PSScriptRoot 'build'
New-Item $classes -ItemType Directory -Force | Out-Null
$compiler=if($JdkBin){Join-Path $JdkBin 'javac.exe'}else{'javac.exe'}
$archiver=if($JdkBin){Join-Path $JdkBin 'jar.exe'}else{'jar.exe'}
& $compiler --release 17 -proc:none -encoding UTF-8 -cp $Loader -d $classes "$PSScriptRoot/src/PawDeckClient.java"
if ($LASTEXITCODE -ne 0){throw 'Java compilation failed'}
& $archiver --create --file "$PSScriptRoot/pawdeck.jar" -C $classes deck/pawdeck/PawDeckClient.class -C $PSScriptRoot fabric.mod.json
if ($LASTEXITCODE -ne 0){throw 'JAR packaging failed'}
