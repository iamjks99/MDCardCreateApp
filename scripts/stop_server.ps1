param(
    [int]$Port = 8088
)

$ErrorActionPreference = "Stop"

$RootDir = (Resolve-Path (Join-Path $PSScriptRoot "..")).Path
$PidFile = Join-Path $RootDir ("logs\server_{0}.pid" -f $Port)

$targetPids = New-Object System.Collections.Generic.HashSet[int]

if (Test-Path $PidFile) {
    $raw = Get-Content -Path $PidFile -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($raw -match '^\d+$') {
        [void]$targetPids.Add([int]$raw)
    }
}

$conns = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
foreach ($c in $conns) {
    if ($c.OwningProcess -gt 0) {
        [void]$targetPids.Add([int]$c.OwningProcess)
    }
}

if ($targetPids.Count -eq 0) {
    if (Test-Path $PidFile) { Remove-Item -Force $PidFile -ErrorAction SilentlyContinue }
    Write-Host "[INFO] No running FastAPI server found on port $Port." -ForegroundColor Yellow
    exit 0
}

$stopped = @()
foreach ($targetPid in $targetPids) {
    $p = Get-Process -Id $targetPid -ErrorAction SilentlyContinue
    if ($p) {
        Stop-Process -Id $targetPid -Force -ErrorAction SilentlyContinue
        $stopped += $targetPid
    }
}

if (Test-Path $PidFile) { Remove-Item -Force $PidFile -ErrorAction SilentlyContinue }

Start-Sleep -Milliseconds 300
$remain = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
if ($remain) {
    Write-Host "[WARN] Process is still listening on port $Port. Check permissions." -ForegroundColor Red
    exit 1
}

if ($stopped.Count -gt 0) {
    Write-Host "[OK] FastAPI server stopped (Port: $Port, PID: $($stopped -join ', '))" -ForegroundColor Green
} else {
    Write-Host "[INFO] Stale PID file cleaned up. No running server on port $Port." -ForegroundColor Yellow
}
exit 0
