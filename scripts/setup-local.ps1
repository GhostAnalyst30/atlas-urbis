# Setup local Atlas Urbis — Windows (sin Docker)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path | Split-Path -Parent
Set-Location $Root

Write-Host ">>> Atlas Urbis — setup local" -ForegroundColor Red

if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "Creado .env desde .env.example"
}

if (-not (Test-Path ".venv")) {
    python -m venv .venv
}

& .\.venv\Scripts\pip install -e ".[dev]"
& .\.venv\Scripts\python data/pipelines/seed_geojson.py

Set-Location apps/web
npm install

Write-Host ""
Write-Host ">>> Listo. En dos terminales:" -ForegroundColor Green
Write-Host "  1) cd $Root && .\.venv\Scripts\uvicorn atlas_api.main:app --reload --port 8000"
Write-Host "  2) cd $Root\apps\web && npm run dev"
Write-Host "  Web: http://localhost:5173  API: http://localhost:8000/health"
