param([string]$PythonPath = 'python')
$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $projectRoot
& $PythonPath -m venv .venv
if ($LASTEXITCODE -ne 0) { throw 'Python 3.12+ kurulumu gerekli; -PythonPath ile yol verin.' }
& '.\.venv\Scripts\python.exe' -m pip install -r backend/requirements-lock.txt
if ($LASTEXITCODE -ne 0) { throw 'Backend bağımlılıkları kurulamadı.' }
Push-Location frontend
try {
    & npm.cmd ci
    if ($LASTEXITCODE -ne 0) { throw 'Frontend bağımlılıkları kurulamadı.' }
    & npm.cmd run build
    if ($LASTEXITCODE -ne 0) { throw 'Frontend derlenemedi.' }
} finally { Pop-Location }
Write-Output 'Kurulum tamamlandı. .\scripts\start.ps1 ile başlatın.'
