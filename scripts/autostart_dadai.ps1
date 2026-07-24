Set-StrictMode -Version Latest
$ErrorActionPreference = "Stop"
if (Get-Variable -Name PSNativeCommandUseErrorActionPreference -ErrorAction SilentlyContinue) {
    $PSNativeCommandUseErrorActionPreference = $false
}

$ProjectRoot = Split-Path -Parent $PSScriptRoot
$LogDir = Join-Path $ProjectRoot "data"
$LogFile = Join-Path $LogDir "autostart.log"

if (-not (Test-Path $LogDir)) {
    New-Item -ItemType Directory -Path $LogDir -Force | Out-Null
}

function Write-Log {
    param([string]$Message)
    $timestamp = Get-Date -Format "yyyy-MM-dd HH:mm:ss"
    Add-Content -Path $LogFile -Value "[$timestamp] $Message"
}

function Invoke-CmdQuiet {
    param([string]$Command)
    $process = Start-Process -FilePath "cmd.exe" -ArgumentList "/c $Command" -NoNewWindow -Wait -PassThru
    return $process.ExitCode
}

Set-Location $ProjectRoot
Write-Log "Autostart script started."

$maxAttempts = 80
$attempt = 0
$dockerReady = $false

while ($attempt -lt $maxAttempts) {
    $exitCode = Invoke-CmdQuiet "docker info >nul 2>nul"
    if ($exitCode -eq 0) {
        $dockerReady = $true
        break
    }
    $attempt += 1
    Start-Sleep -Seconds 3
}

if (-not $dockerReady) {
    Write-Log "Docker engine not ready after waiting. Skip startup."
    exit 1
}

Write-Log "Docker engine is ready. Running docker compose up -d."
$composeExitCode = Invoke-CmdQuiet "docker compose up -d"
if ($composeExitCode -eq 0) {
    Write-Log "Dadai started successfully."
    exit 0
}

Write-Log "Failed to start Dadai with docker compose."
exit 1
