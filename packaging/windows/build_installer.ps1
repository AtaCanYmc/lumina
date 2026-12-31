# Builds dist\Lumina-windows-setup.exe. Needs PyInstaller and Inno Setup 6.3 or later.
$ErrorActionPreference = "Stop"
Set-Location (Join-Path $PSScriptRoot "..\..")

python -m PyInstaller --noconfirm --clean packaging\Lumina.spec
if ($LASTEXITCODE -ne 0) { throw "PyInstaller failed." }

$version = python -c "import sys; sys.path.insert(0, 'src'); from lumina import __version__; print(__version__)"
$iscc = (Get-Command iscc -ErrorAction SilentlyContinue).Source
if (-not $iscc) { $iscc = "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe" }
& $iscc "/DAppVersion=$version" packaging\windows\lumina.iss
if ($LASTEXITCODE -ne 0) { throw "Inno Setup failed." }
