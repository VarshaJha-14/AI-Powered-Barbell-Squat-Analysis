$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host "Building frontend..." -ForegroundColor Cyan
Push-Location "$Root\frontend"
npm run build
Pop-Location

Write-Host "Starting Novulis Squat Analyzer on http://127.0.0.1:8000 ..." -ForegroundColor Green
Push-Location "$Root\backend"
& "$Root\.venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8000
Pop-Location
