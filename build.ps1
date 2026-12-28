# ChatArchive build script
# Run from the project root: .\build.ps1
# Output: dist/release-<id>/ChatArchive.zip

$ErrorActionPreference = "Stop"
$rootDir = $PSScriptRoot

# â--â-- Prerequisites â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--

foreach ($cmd in @("npm", "python")) {
    if (-not (Get-Command $cmd -ErrorAction SilentlyContinue)) {
        Write-Error "$cmd not found. Ensure it is installed and on your PATH."
        exit 1
    }
}

# â--â-- Step 1: Build the React frontend â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--â--

Write-Host ""
Write-Host "=== Step 1/2: Building frontend ===" -ForegroundColor Cyan
Push-Location (Join-Path $rootDir "frontend")
try {
    npm install
    if ($LASTEXITCODE -ne 0) { throw "npm install failed." }
    npm run build
    if ($LASTEXITCODE -ne 0) { throw "Frontend build failed." }
} finally {
    Pop-Location
}

$frontendDist = Join-Path $rootDir "frontend/dist"
if (-not (Test-Path -LiteralPath $frontendDist -PathType Container)) {
    throw "Frontend build failed. The output directory is missing."
}

$venvPython = Join-Path $rootDir "backend/.venv/Scripts/python.exe"
$venvPyInstaller = Join-Path $rootDir "backend/.venv/Scripts/pyinstaller.exe"
if (-not (Test-Path -LiteralPath $venvPython -PathType Leaf)) {
    throw "The backend environment is missing. Run uv sync from backend first."
}
if (-not (Test-Path -LiteralPath $venvPyInstaller -PathType Leaf)) {
    uv pip install --python $venvPython pyinstaller --quiet
    if ($LASTEXITCODE -ne 0) { throw "PyInstaller installation failed." }
}

Write-Host ""
Write-Host "=== Step 2/2: Building the Windows release ===" -ForegroundColor Cyan
$releaseName = "release-$([Guid]::NewGuid().ToString('N'))"
$releaseDir = Join-Path $rootDir "dist/$releaseName"
$workDir = Join-Path $rootDir "build/$releaseName"
$stagedApp = Join-Path $releaseDir "ChatArchive"
$specPath = Join-Path $rootDir "chatarchive.spec"

& $venvPyInstaller $specPath --distpath $releaseDir --workpath $workDir
if ($LASTEXITCODE -ne 0) { throw "PyInstaller build failed." }

$exePath = Join-Path $stagedApp "ChatArchive.exe"
if (-not (Test-Path -LiteralPath $exePath -PathType Leaf)) {
    throw "PyInstaller output is missing ChatArchive.exe."
}

$unsafeEntry = Get-ChildItem -LiteralPath $stagedApp -Force -Recurse | Where-Object {
    $_.Name -eq ".env" -or $_.Name -like ".env.*" -or
    $_.Name -like "*.log" -or $_.Name -like "*.log.*" -or
    ($_.Attributes -band [System.IO.FileAttributes]::ReparsePoint)
} | Select-Object -First 1
if ($unsafeEntry) {
    throw "Release output contains a runtime file or link. No release ZIP was published."
}

$pendingZip = Join-Path $workDir "ChatArchive.zip"
$releaseZip = Join-Path $releaseDir "ChatArchive.zip"
Compress-Archive -LiteralPath $stagedApp -DestinationPath $pendingZip
Move-Item -LiteralPath $pendingZip -Destination $releaseZip

Write-Host ""
Write-Host "Build complete." -ForegroundColor Green
Write-Host "Executable: $exePath"
Write-Host "Share this ZIP: $releaseZip"
Write-Host 'Set up the Windows app with %LOCALAPPDATA%\ChatArchive\.env.'
