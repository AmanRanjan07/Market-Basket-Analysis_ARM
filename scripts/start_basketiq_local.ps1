# ============================================================
# BasketIQ Local Startup Script (Windows PowerShell 5.1+)
# Supports:
#   Mode A (Default): Quick Demo Mode (H2 ephemeral in-memory)
#   Mode B (-Mode mysql): MySQL Persistent Mode (dev profile)
# ============================================================
# Usage:
#   .\scripts\start_basketiq_local.ps1
#   .\scripts\start_basketiq_local.ps1 -Mode mysql
#   .\scripts\start_basketiq_local.ps1 -AutoPort
# Stop:
#   .\scripts\stop_basketiq_local.ps1
# ============================================================

param(
    [ValidateSet("demo", "mysql")]
    [string]$Mode = "",
    [int]$AiPort = 8000,
    [int]$BackendPort = 8081,
    [int]$FrontendPort = 5173,
    [switch]$AutoPort,
    [switch]$SkipHealthCheck
)

$ErrorActionPreference = "Stop"
$ROOT = Split-Path -Parent $PSScriptRoot
$LOGS = Join-Path $ROOT "logs"
$PIDS_FILE = Join-Path $ROOT ".basketiq_pids.json"

function Write-Header([string]$msg) {
    Write-Host ""
    Write-Host "  $msg" -ForegroundColor Cyan
    Write-Host "  $('─' * $msg.Length)" -ForegroundColor DarkCyan
}
function Write-OK([string]$msg)   { Write-Host "  [OK]   $msg" -ForegroundColor Green }
function Write-INFO([string]$msg) { Write-Host "  [INFO] $msg" -ForegroundColor Gray }
function Write-ERR([string]$msg)  { Write-Host "  [ERR]  $msg" -ForegroundColor Red }

function New-RandomSecret([int]$bytes = 32) {
    $buf = New-Object byte[] $bytes
    $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
    try { $rng.GetBytes($buf) } finally { $rng.Dispose() }
    return [Convert]::ToBase64String($buf)
}

function Find-FreePort([int]$preferred) {
    $port = $preferred
    while ($port -lt ($preferred + 200)) {
        $occ = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
        if (-not $occ) { return $port }
        $port++
    }
    throw "No free port found near $preferred"
}

function Find-MysqlExe {
    $cmd = Get-Command mysql -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }
    $found = Get-ChildItem "C:\Program Files\MySQL" -Recurse -Filter "mysql.exe" -ErrorAction SilentlyContinue |
        Sort-Object FullName -Descending | Select-Object -First 1
    if ($found) { return $found.FullName }
    return $null
}

# Resolve effective mode (respect explicit -Mode, else SPRING_PROFILES_ACTIVE=dev -> mysql, else demo)
if (-not $Mode) {
    if ($env:SPRING_PROFILES_ACTIVE -eq "dev") { $Mode = "mysql" } else { $Mode = "demo" }
}
$activeProfile = if ($Mode -eq "mysql") { "dev" } else { "demo" }

Write-Host ""
Write-Host "  BasketIQ — Enhanced Market-Basket Analysis & Retail Analytics" -ForegroundColor Green
Write-Host "  KL University | CSE-1 Batch 95 | DSCI-07" -ForegroundColor DarkGreen
Write-Host ""

# ── 1. Check required runtime dependencies ───────────────────────────────────
Write-Header "Pre-flight: checking required dependencies"

foreach ($cmd in @("java", "mvn", "node")) {
    if (-not (Get-Command $cmd -ErrorAction SilentlyContinue)) {
        Write-ERR "Missing required command '$cmd' in PATH. Install it and run .\scripts\setup_basketiq.ps1."
        exit 1
    }
    Write-OK "Found $cmd"
}

$requiredFiles = @(
    (Join-Path $ROOT "ai-service\.venv\Scripts\python.exe"),
    (Join-Path $ROOT "ai-service\main.py"),
    (Join-Path $ROOT "backend\pom.xml"),
    (Join-Path $ROOT "frontend\node_modules\.bin\vite.cmd"),
    (Join-Path $ROOT "backend\src\main\resources\catalogue\basketiq_catalogue_v1.json")
)
foreach ($f in $requiredFiles) {
    if (-not (Test-Path $f)) {
        Write-ERR "Required project file missing: $f. Run .\scripts\setup_basketiq.ps1 first."
        exit 1
    }
    Write-OK (Split-Path -Leaf $f)
}

# ── 2. Safe repeated-startup & port availability check ───────────────────────
Write-Header "Pre-flight: checking ports"

if (Test-Path $PIDS_FILE) {
    try {
        $existing = Get-Content $PIDS_FILE -Raw | ConvertFrom-Json
        $aliveCount = 0
        $rootEscaped = [Regex]::Escape($ROOT)
        foreach ($pidVal in @($existing.AIProcessId, $existing.BootProcessId, $existing.ViteProcessId)) {
            if ($pidVal) {
                $wmi = Get-CimInstance Win32_Process -Filter "ProcessId = $([int]$pidVal)" -ErrorAction SilentlyContinue
                if ($wmi -and (([string]$wmi.CommandLine) -match $rootEscaped)) {
                    $aliveCount++
                }
            }
        }
        if ($aliveCount -gt 0) {
            Write-INFO "BasketIQ from '$ROOT' already has $aliveCount active process(es). Run .\scripts\stop_basketiq_local.ps1 first for a clean restart."
            exit 0
        } else {
            Remove-Item $PIDS_FILE -Force -ErrorAction SilentlyContinue
        }
    } catch {
        Remove-Item $PIDS_FILE -Force -ErrorAction SilentlyContinue
    }
}

foreach ($pSpec in @(
    @{ Name = "AiPort"; Value = $AiPort; Setter = { param($v) $script:AiPort = $v } },
    @{ Name = "BackendPort"; Value = $BackendPort; Setter = { param($v) $script:BackendPort = $v } },
    @{ Name = "FrontendPort"; Value = $FrontendPort; Setter = { param($v) $script:FrontendPort = $v } }
)) {
    $occ = Get-NetTCPConnection -LocalPort $pSpec.Value -State Listen -ErrorAction SilentlyContinue
    if ($occ) {
        if ($AutoPort) {
            $free = Find-FreePort ($pSpec.Value + 1)
            & $pSpec.Setter $free
            Write-INFO "Port $($pSpec.Value) is occupied; using free port $free for $($pSpec.Name)"
        } else {
            $ownerPids = ($occ | Select-Object -ExpandProperty OwningProcess -Unique) -join ", "
            Write-ERR "Port $($pSpec.Value) is already in use by PID(s): $ownerPids. Free the port, stop the conflicting stack, or pass -AutoPort."
            exit 1
        }
    } else {
        Write-OK "Port $($pSpec.Value) is free"
    }
}

New-Item -ItemType Directory -Force -Path $LOGS | Out-Null

$startedPids = @()
function Cleanup-Started {
    foreach ($p in $startedPids) {
        if ($p) {
            Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object { $_.ParentProcessId -eq $p } | ForEach-Object {
                Stop-Process -Id $_.ProcessId -Force -ErrorAction SilentlyContinue
            }
            Stop-Process -Id $p -Force -ErrorAction SilentlyContinue
        }
    }
    Remove-Item $PIDS_FILE -Force -ErrorAction SilentlyContinue
}

# ── 3. Secrets & Mode Configuration ──────────────────────────────────────────
if (-not $env:JWT_SECRET) {
    $env:JWT_SECRET = New-RandomSecret 32
    Write-INFO "Generated ephemeral local JWT_SECRET"
}
if ($env:INTERNAL_SERVICE_SECRET -and -not $env:AI_INTERNAL_KEY) {
    $env:AI_INTERNAL_KEY = $env:INTERNAL_SERVICE_SECRET
} elseif ($env:AI_INTERNAL_KEY -and -not $env:INTERNAL_SERVICE_SECRET) {
    $env:INTERNAL_SERVICE_SECRET = $env:AI_INTERNAL_KEY
} elseif (-not $env:INTERNAL_SERVICE_SECRET -and -not $env:AI_INTERNAL_KEY) {
    $genInternal = New-RandomSecret 32
    $env:INTERNAL_SERVICE_SECRET = $genInternal
    $env:AI_INTERNAL_KEY = $genInternal
    Write-INFO "Generated ephemeral local INTERNAL_SERVICE_SECRET / AI_INTERNAL_KEY"
}
$env:ASSISTANT_PROVIDER_MODE = if ($env:ASSISTANT_PROVIDER_MODE) { $env:ASSISTANT_PROVIDER_MODE } else { "mock" }

if ($activeProfile -eq "dev") {
    $missing = @()
    foreach ($v in @("SPRING_DATASOURCE_URL", "SPRING_DATASOURCE_USERNAME", "SPRING_DATASOURCE_PASSWORD")) {
        if (-not [Environment]::GetEnvironmentVariable($v)) { $missing += $v }
    }
    if ($missing.Count -gt 0) {
        Write-ERR "Missing required MySQL env vars for mysql mode: $($missing -join ', ')"
        exit 1
    }
    $mysqlExe = Find-MysqlExe
    if ($mysqlExe) {
        $psi = New-Object System.Diagnostics.ProcessStartInfo
        $psi.FileName = $mysqlExe
        $psi.Arguments = "--protocol=TCP --host=127.0.0.1 --port=3306 --user=$($env:SPRING_DATASOURCE_USERNAME) --batch --skip-column-names --execute=""SELECT 1;"""
        $psi.UseShellExecute = $false
        $psi.RedirectStandardOutput = $true
        $psi.RedirectStandardError = $true
        $psi.CreateNoWindow = $true
        $psi.EnvironmentVariables["MYSQL_PWD"] = $env:SPRING_DATASOURCE_PASSWORD

        $proc = [System.Diagnostics.Process]::Start($psi)
        $outText = $proc.StandardOutput.ReadToEnd().Trim()
        $null = $proc.StandardError.ReadToEnd()
        $proc.WaitForExit(10000) | Out-Null
        $exitCode = $proc.ExitCode
        $psi.EnvironmentVariables.Remove("MYSQL_PWD")
        Remove-Item Env:MYSQL_PWD -ErrorAction SilentlyContinue

        if ($exitCode -ne 0 -or $outText -ne "1") {
            Write-ERR "MySQL TCP authentication pre-flight failed for user '$($env:SPRING_DATASOURCE_USERNAME)' on 127.0.0.1:3306 (exit $exitCode)."
            exit 1
        }
        Write-OK "MySQL TCP pre-flight connection verified for '$($env:SPRING_DATASOURCE_USERNAME)'"
    }
}

# ── 4. Start FastAPI AI Service ──────────────────────────────────────────────
Write-Header "Starting AI Service (FastAPI, port $AiPort)"
$aiOut = Join-Path $LOGS "ai-service.out.log"
$aiErr = Join-Path $LOGS "ai-service.err.log"
$aiPy = Join-Path $ROOT "ai-service\.venv\Scripts\python.exe"
$aiDir = Join-Path $ROOT "ai-service"

$aiProc = Start-Process -FilePath $aiPy `
    -ArgumentList "-m", "uvicorn", "main:app", "--host", "127.0.0.1", "--port", "$AiPort" `
    -WorkingDirectory $aiDir `
    -WindowStyle Hidden -PassThru `
    -RedirectStandardOutput $aiOut -RedirectStandardError $aiErr
$startedPids += $aiProc.Id
Write-INFO "AI Service started (PID $($aiProc.Id))"

# ── 5. Start Spring Boot Backend ─────────────────────────────────────────────
Write-Header "Starting Backend (Spring Boot '$activeProfile' profile, port $BackendPort)"
$bootOut = Join-Path $LOGS "backend.out.log"
$bootErr = Join-Path $LOGS "backend.err.log"
$beDir = Join-Path $ROOT "backend"

$env:SPRING_PROFILES_ACTIVE = $activeProfile
$env:SERVER_PORT = "$BackendPort"
$env:AI_SERVICE_URL = "http://127.0.0.1:$AiPort"
$env:CORS_ALLOWED_ORIGINS = "http://localhost:$FrontendPort,http://127.0.0.1:$FrontendPort"

if ($activeProfile -eq "demo") {
    $env:DEMO_ADMIN_SEED_ENABLED = "true"
    if (-not $env:APP_TEST_ADMIN_EMAIL) { $env:APP_TEST_ADMIN_EMAIL = "admin@gmail.com" }
    if (-not $env:APP_TEST_ADMIN_PASSWORD) { $env:APP_TEST_ADMIN_PASSWORD = "admin@1234" }
}

$bootProc = Start-Process -FilePath "cmd.exe" `
    -ArgumentList "/c", "mvn spring-boot:run" `
    -WorkingDirectory $beDir `
    -WindowStyle Hidden -PassThru `
    -RedirectStandardOutput $bootOut -RedirectStandardError $bootErr
$startedPids += $bootProc.Id
Write-INFO "Backend launcher started (PID $($bootProc.Id))"

# ── 6. Start Vite Frontend ───────────────────────────────────────────────────
Write-Header "Starting Frontend (Vite, port $FrontendPort)"
$viteOut = Join-Path $LOGS "frontend.out.log"
$viteErr = Join-Path $LOGS "frontend.err.log"
$feDir = Join-Path $ROOT "frontend"

$env:VITE_API_BASE_URL = "http://localhost:$BackendPort/api"
$viteProc = Start-Process -FilePath "cmd.exe" `
    -ArgumentList "/c", "`".\node_modules\.bin\vite.cmd`" --port $FrontendPort --host localhost" `
    -WorkingDirectory $feDir `
    -WindowStyle Hidden -PassThru `
    -RedirectStandardOutput $viteOut -RedirectStandardError $viteErr
$startedPids += $viteProc.Id
Write-INFO "Frontend launcher started (PID $($viteProc.Id))"

$jobState = @{
    AIProcessId   = $aiProc.Id
    BootProcessId = $bootProc.Id
    ViteProcessId = $viteProc.Id
    RepoRoot      = $ROOT
    Mode          = $Mode
    Ports         = @{ AI = $AiPort; Backend = $BackendPort; Frontend = $FrontendPort }
    StartedAt     = (Get-Date -Format "o")
}
$jobState | ConvertTo-Json -Depth 3 | Set-Content $PIDS_FILE -Encoding UTF8

# ── 7. Health Checks ─────────────────────────────────────────────────────────
if (-not $SkipHealthCheck) {
    Write-Header "Waiting for services to become healthy..."

    function Wait-Healthy([string]$url, [int]$maxWait = 90) {
        $start = Get-Date
        while (((Get-Date) - $start).TotalSeconds -lt $maxWait) {
            try {
                $r = Invoke-WebRequest $url -UseBasicParsing -TimeoutSec 5
                if ($r.StatusCode -eq 200) { return $true }
            } catch {}
            Start-Sleep 3
        }
        return $false
    }

    if (Wait-Healthy "http://127.0.0.1:$AiPort/health" 60) {
        Write-OK "AI Service healthy at http://127.0.0.1:$AiPort"
    } else {
        Write-ERR "AI Service failed health check within 60s. Check $aiErr"
        Cleanup-Started
        exit 1
    }

    if (Wait-Healthy "http://localhost:$BackendPort/api/categories" 120) {
        $catCount = 0
        for ($i = 0; $i -lt 10; $i++) {
            try {
                $catJson = (Invoke-WebRequest "http://localhost:$BackendPort/api/categories" -UseBasicParsing -TimeoutSec 5).Content | ConvertFrom-Json
                $catCount = ($catJson.data | Measure-Object).Count
                if ($catCount -ge 10) { break }
            } catch {}
            Start-Sleep 2
        }
        if ($catCount -lt 10) {
            Write-ERR "Backend responded but seeded only $catCount categories (expected 10). Check $bootOut"
            Cleanup-Started
            exit 1
        }
        Write-OK "Backend healthy at http://localhost:$BackendPort ($catCount categories seeded)"
    } else {
        Write-ERR "Backend failed health check within 120s. Check $bootOut and $bootErr"
        Cleanup-Started
        exit 1
    }

    if (Wait-Healthy "http://localhost:$FrontendPort" 30) {
        Write-OK "Frontend ready at http://localhost:$FrontendPort"
    } else {
        Write-ERR "Frontend failed health check within 30s. Check $viteErr"
        Cleanup-Started
        exit 1
    }
}

# ── 8. Summary (no secrets printed) ──────────────────────────────────────────
Write-Host ""
Write-Host "  ===============================================================" -ForegroundColor Green
Write-Host "   BasketIQ is running!" -ForegroundColor Green
Write-Host "  ===============================================================" -ForegroundColor Green
Write-Host ""
Write-Host "   Research Home       ->  http://localhost:$FrontendPort" -ForegroundColor Cyan
Write-Host "   Analytics Workspace ->  http://localhost:$FrontendPort/analytics" -ForegroundColor Cyan
Write-Host "   Supermarket Demo    ->  http://localhost:$FrontendPort/shop" -ForegroundColor Cyan
Write-Host "   Backend API         ->  http://localhost:$BackendPort" -ForegroundColor Cyan
Write-Host "   AI Service          ->  http://127.0.0.1:$AiPort" -ForegroundColor Cyan
Write-Host ""
$dbModeLabel = if ($activeProfile -eq "dev") { "MySQL persistent (dev profile)" } else { "H2 ephemeral in-memory (Quick Demo Mode - resets on restart)" }
Write-Host "   Database Mode:  $dbModeLabel" -ForegroundColor Gray
Write-Host "   AI Assistant:   Mock mode (no live Gemini API calls)" -ForegroundColor Gray
Write-Host "   Logs:           $LOGS" -ForegroundColor Gray
Write-Host ""
Write-Host "   Stop all:       .\scripts\stop_basketiq_local.ps1" -ForegroundColor DarkGray
Write-Host ""
