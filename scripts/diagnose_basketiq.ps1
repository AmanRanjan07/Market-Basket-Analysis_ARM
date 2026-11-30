# ============================================================================
# BasketIQ Environment & Integrity Diagnostics (Windows PowerShell 5.1+)
# Usage:  .\scripts\diagnose_basketiq.ps1
# ============================================================================

$ErrorActionPreference = "Continue"
$ROOT = Split-Path -Parent $PSScriptRoot

function Write-OK([string]$msg)   { Write-Host "  [OK]   $msg" -ForegroundColor Green }
function Write-WARN([string]$msg) { Write-Host "  [WARN] $msg" -ForegroundColor Yellow }
function Write-ERR([string]$msg)  { Write-Host "  [ERR]  $msg" -ForegroundColor Red }

Write-Host ""
Write-Host "  BasketIQ Environment Diagnostics" -ForegroundColor Cyan
Write-Host "  Root: $ROOT" -ForegroundColor Gray
Write-Host ""

foreach ($cmd in @("python", "java", "mvn", "node", "npm")) {
    $c = Get-Command $cmd -ErrorAction SilentlyContinue
    if ($c) { Write-OK "$cmd -> $($c.Source)" } else { Write-ERR "Missing $cmd in PATH" }
}

$venvPy = Join-Path $ROOT "ai-service\.venv\Scripts\python.exe"
if (Test-Path $venvPy) { Write-OK "Python venv -> $venvPy" } else { Write-WARN "Missing ai-service\.venv (run .\scripts\setup_basketiq.ps1)" }

$viteCmd = Join-Path $ROOT "frontend\node_modules\.bin\vite.cmd"
if (Test-Path $viteCmd) { Write-OK "Frontend Vite -> $viteCmd" } else { Write-WARN "Missing frontend\node_modules (run .\scripts\setup_basketiq.ps1)" }

$mysqlCmd = Get-Command mysql -ErrorAction SilentlyContinue
if ($mysqlCmd) {
    Write-OK "MySQL CLI -> $($mysqlCmd.Source)"
} else {
    $foundMysql = Get-ChildItem "C:\Program Files\MySQL" -Recurse -Filter "mysql.exe" -ErrorAction SilentlyContinue | Select-Object -First 1
    if ($foundMysql) { Write-OK "MySQL CLI (detected) -> $($foundMysql.FullName)" } else { Write-WARN "MySQL CLI not detected (optional; not required for Quick Demo Mode)" }
}

Write-Host ""
Write-Host "  Ports (8000, 8081, 5173):" -ForegroundColor Cyan
foreach ($p in @(8000, 8081, 5173)) {
    $occ = Get-NetTCPConnection -LocalPort $p -State Listen -ErrorAction SilentlyContinue
    if ($occ) {
        $pids = ($occ | Select-Object -ExpandProperty OwningProcess -Unique) -join ", "
        Write-WARN "Port $p in use by PID(s): $pids"
    } else {
        Write-OK "Port $p is free"
    }
}

Write-Host ""
Write-Host "  Frozen Research Artifact SHA-256 Check:" -ForegroundColor Cyan
$expectedHashes = @{
    "data\artifacts\phase9\frozen_experimental_protocol.json"                     = "96F99E150ABBB546079B4F83F429A8F270F67B17868AF8FB1DAE62FC8B5A70B1"
    "data\artifacts\phase9\uci_online_retail_ii\frozen_experimental_protocol.json" = "CB9FFAC5DC1562438CA0E77F881894702691C8386809EB6062E768279874E618"
    "data\external\uci_online_retail_ii\raw\online_retail_II.xlsx"                = "BCBE73B35F5B7BABF197FB0CB983A11F5D9FF929078D4AA53D171B1F2DF2E980"
    "data\processed\basketiq_synthetic\orders.csv"                                 = "AB67D3FF811FA29FF3FB1E2F4B67B2423D1329120DC982592EC03172EDAAFDE0"
    "data\processed\basketiq_synthetic\products.csv"                               = "12BDBB117CFACABE0DCA264AB68E879E5A7F61E02257A9C4254B0CE1964B6C36"
}
foreach ($rel in $expectedHashes.Keys) {
    $full = Join-Path $ROOT $rel
    if (-not (Test-Path $full)) {
        Write-ERR "MISSING: $rel"
    } else {
        $actual = (Get-FileHash -Algorithm SHA256 $full).Hash.ToUpperInvariant()
        if ($actual -eq $expectedHashes[$rel]) {
            Write-OK "$rel"
        } else {
            Write-ERR "HASH MISMATCH: $rel"
        }
    }
}
Write-Host ""
