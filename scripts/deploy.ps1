# Full deploy: GitHub repo + optional S3 export
param(
    [string]$RepoName = "cresta-agent-call-export",
    [switch]$SkipS3
)

$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot
Set-Location $Root

function Import-DotEnv {
    param([string]$Path)
    if (-not (Test-Path $Path)) { return }
    Get-Content $Path | ForEach-Object {
        if ($_ -match '^\s*#' -or $_ -notmatch '^\s*([^=]+)=(.*)$') { return }
        $name = $matches[1].Trim()
        $value = $matches[2].Trim()
        Set-Item -Path "env:$name" -Value $value
    }
}

Write-Host "==> Ensuring GitHub authentication"
$ghAuth = gh auth status 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "GitHub login required. Complete browser auth when prompted."
    gh auth login --hostname github.com --git-protocol https --web
}

Write-Host "==> Creating GitHub repo and pushing code"
if (-not (git remote get-url origin 2>$null)) {
    gh repo create $RepoName --public --source . --remote origin --push
} else {
    git push -u origin main
}

if ($SkipS3) {
    Write-Host "Skipped S3 export."
    exit 0
}

Import-DotEnv (Join-Path $Root ".env")
if (-not $env:S3_BUCKET) {
    Write-Host "No .env with S3_BUCKET found. Create .env from .env.example and rerun."
    exit 0
}

Write-Host "==> Running export to S3"
python scripts/export_agent_metrics.py
