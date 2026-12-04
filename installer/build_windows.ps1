param(
    [string]$Version = "1.0.0"
)

$ErrorActionPreference = "Stop"
$RepoRoot = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
Set-Location $RepoRoot

Write-Host "1/4 Building Nuxt static frontend..."
Set-Location (Join-Path $RepoRoot "frontend")
npm ci
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
npm run generate
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
Set-Location $RepoRoot

Write-Host "2/4 Installing Python build deps + PyInstaller..."
python -m pip install --upgrade pip
python -m pip install -r requirements.txt pyinstaller
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "3/4 Packaging PyInstaller bundle..."
pyinstaller installer/chronicles.spec --clean --noconfirm
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

if (Test-Path "dist/ChroniclesOfTindirin/.env") {
    throw "ERROR: .env must never be bundled!"
}

$iscc = Get-Command iscc -ErrorAction SilentlyContinue
if (-not $iscc) {
    $fallback = "C:\Program Files (x86)\Inno Setup 6\ISCC.exe"
    if (Test-Path $fallback) { $iscc = Get-Item $fallback }
}
if (-not $iscc) {
    throw "Inno Setup 6 (iscc) not found. Install Inno Setup 6 and retry."
}

Write-Host "4/4 Compiling Windows Installer..."
& $iscc "/DAppVersion=$Version" "installer/windows.iss"
if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Write-Host "Done! Output in installer/Output/ChroniclesOfTindirin-Setup-$Version.exe"
