param([int]$Port = 8000)
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $projectRoot
$projectPython = Join-Path $projectRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $projectPython)) { throw 'Önce scripts/setup.ps1 çalıştırın.' }
if (-not (Test-Path -LiteralPath (Join-Path $projectRoot 'frontend\dist\index.html'))) { throw 'Önce frontend içinde npm ci ve npm run build çalıştırın.' }
& $projectPython -m uvicorn finguardsim.app:create_app --factory --app-dir backend --host 127.0.0.1 --port $Port
exit $LASTEXITCODE
