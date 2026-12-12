$ErrorActionPreference = 'Stop'
$projectRoot = Split-Path -Parent $PSScriptRoot
$target = Join-Path $projectRoot 'data\raw\amlsim'
New-Item -ItemType Directory -Force -Path $target | Out-Null
$commit = Invoke-RestMethod -Uri 'https://api.github.com/repos/IBM/AMLSim/commits/master' -Headers @{ 'User-Agent' = 'FinGuardSim-research-prototype' }
$revision = [string]$commit.sha
if ($revision -notmatch '^[0-9a-f]{40}$') { throw 'Unexpected source revision' }
@{sha=$revision;source='https://github.com/IBM/AMLSim';retrieved_at=[DateTime]::UtcNow.ToString('o')} | ConvertTo-Json | Set-Content -LiteralPath (Join-Path $target 'commit.json') -Encoding utf8
foreach ($file in @('alerts.csv','tx.csv','accounts.csv')) {
    $uri = 'https://raw.githubusercontent.com/IBM/AMLSim/' + $revision + '/sample/outputs/' + $file
    Invoke-WebRequest -Uri $uri -OutFile (Join-Path $target $file)
}
Invoke-WebRequest -Uri ('https://raw.githubusercontent.com/IBM/AMLSim/' + $revision + '/LICENSE') -OutFile (Join-Path $target 'LICENSE')
Get-ChildItem -LiteralPath $target -File | ForEach-Object { Get-FileHash -LiteralPath $_.FullName -Algorithm SHA256 } | Select-Object Hash,Path
