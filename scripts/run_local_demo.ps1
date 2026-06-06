# Local end-to-end demo: ClickHouse -> CSV (no AWS required)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $PSScriptRoot

Set-Location $Root

Write-Host "Starting ClickHouse..."
docker compose up -d
Start-Sleep -Seconds 5

Write-Host "Installing Python dependencies..."
pip install -q -r requirements.txt

$env:CLICKHOUSE_HOST = "localhost"
$env:CLICKHOUSE_PORT = "8123"
$env:CLICKHOUSE_USER = "default"
$env:CLICKHOUSE_PASSWORD = ""
$env:CLICKHOUSE_DATABASE = "default"
$env:LOCAL_OUTPUT_DIR = Join-Path $Root "output"

Write-Host "Seeding sample data..."
python scripts/seed_sample_data.py

Write-Host "Running export..."
python scripts/export_agent_metrics.py

Write-Host "Done. Check the output/ folder for the generated CSV."
