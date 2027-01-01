# Installs dist\Lumina-windows-setup.exe, runs the app's self-test on a photo and
# uninstalls it. Writes the screenshots and result.txt to self-test.
param([Parameter(Mandatory)][string]$Photo)
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..\..")

$setup = Start-Process dist/Lumina-windows-setup.exe "/VERYSILENT /SUPPRESSMSGBOXES /NORESTART" -Wait -PassThru
if ($setup.ExitCode -ne 0) { throw "The installer failed with code $($setup.ExitCode)." }
$folder = "$env:LOCALAPPDATA\Programs\Lumina Studio"
$app = Start-Process "$folder\Lumina.exe" "--self-test $Photo self-test" -Wait -PassThru
Get-Content self-test/result.txt
if ($app.ExitCode -ne 0) { throw "The self-test failed." }
Start-Process "$folder\unins000.exe" "/VERYSILENT /SUPPRESSMSGBOXES" -Wait
if (Test-Path "$folder\Lumina.exe") { throw "The uninstaller left the app behind." }
