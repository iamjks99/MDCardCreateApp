param(
    [int]$Port = 8088,
    [string]$BindHost = "127.0.0.1"
)

$ErrorActionPreference = "Stop"

$RootDir = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$VenvPy = Join-Path $RootDir ".venv\Scripts\python.exe"
$LogDir = Join-Path $RootDir "logs"
$PidFile = Join-Path $LogDir ("server_{0}.pid" -f $Port)
$OutLog = Join-Path $LogDir ("server_{0}.log" -f $Port)
$ErrLog = Join-Path $LogDir ("server_{0}.err.log" -f $Port)

if (-not (Test-Path $VenvPy)) {
    Write-Host "[ERROR] .venv Python not found: $VenvPy" -ForegroundColor Red
    exit 1
}

if (-not (Test-Path $LogDir)) {
    New-Item -ItemType Directory -Path $LogDir -Force | Out-Null
}

$existing = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue | Select-Object -First 1
if ($existing) {
    Write-Host "[INFO] FastAPI server is already running on port $Port (PID: $($existing.OwningProcess))" -ForegroundColor Yellow
    Write-Host "  Web UI : http://${BindHost}:${Port}/"
    Write-Host "  Swagger: http://${BindHost}:${Port}/docs"
    exit 0
}

$env:PYTHONPATH = $RootDir
$proc = Start-Process `
    -FilePath $VenvPy `
    -ArgumentList @("-m", "uvicorn", "backend.api.main:app", "--host", $BindHost, "--port", "$Port") `
    -WorkingDirectory $RootDir `
    -RedirectStandardOutput $OutLog `
    -RedirectStandardError $ErrLog `
    -WindowStyle Hidden `
    -PassThru

Set-Content -Path $PidFile -Value $proc.Id -Encoding ascii

$ready = $false
for ($i = 0; $i -lt 25; $i++) {
    Start-Sleep -Milliseconds 300
    if ($proc.HasExited) { break }
    try {
        $resp = Invoke-WebRequest -UseBasicParsing -Uri "http://${BindHost}:${Port}/health" -TimeoutSec 2
        if ($resp.StatusCode -eq 200) {
            $ready = $true
            break
        }
    } catch {
        # Wait for server startup
    }
}

if ($ready) {
    Write-Host "[OK] FastAPI server started (PID: $($proc.Id), Port: $Port)" -ForegroundColor Green
    Write-Host "  Web UI : http://${BindHost}:${Port}/"
    Write-Host "  Swagger: http://${BindHost}:${Port}/docs"
    Write-Host "  Logs   : $OutLog"
    exit 0
}

Write-Host "[ERROR] FastAPI server failed to respond on port $Port. Check error log: $ErrLog" -ForegroundColor Red
exit 1
