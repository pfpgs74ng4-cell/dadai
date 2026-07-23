Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"

$ProjectRoot = Split-Path -Parent $PSScriptRoot
Set-Location $ProjectRoot

if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "Created .env from .env.example"
}

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    python -m venv .venv
}

& ".venv\Scripts\python.exe" -m pip install --upgrade pip
& ".venv\Scripts\pip.exe" install -r requirements.txt

$env:DADAI_HOST = if ($env:DADAI_HOST) { $env:DADAI_HOST } else { "127.0.0.1" }
$env:DADAI_PORT = if ($env:DADAI_PORT) { $env:DADAI_PORT } else { "8787" }

$EnvContent = Get-Content ".env" -Raw
if ($EnvContent -match "DADAI_API_KEY=your-api-key") {
    Write-Host ""
    Write-Host "Warning: .env still contains DADAI_API_KEY=your-api-key"
    Write-Host "Edit .env and set a real model API key before chatting."
    Write-Host ""
}

Write-Host "Starting Dadai at http://$($env:DADAI_HOST):$($env:DADAI_PORT)"
& ".venv\Scripts\uvicorn.exe" app.main:app --host $env:DADAI_HOST --port $env:DADAI_PORT
