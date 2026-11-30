# ============================================================================
# BasketIQ Idempotent Setup Script (Windows PowerShell 5.1+)
# Installs Python virtualenv, Node dependencies (npm ci), and verifies Maven.
# Usage:  .\scripts\setup_basketiq.ps1
# ============================================================================

param(
    [switch]$SkipBackendPrecompile
)

$ErrorActionPreference = "Stop"
$ROOT = Split-Path -Parent $PSScriptRoot

function Write-Header([string]$msg) {
    Write-Host ""
    Write-Host "  $msg" -ForegroundColor Cyan
    Write-Host "  $('─' * $msg.Length)" -ForegroundColor DarkCyan
}
function Write-OK([string]$msg)   { Write-Host "  [OK]   $msg" -ForegroundColor Green }
function Write-INFO([string]$msg) { Write-Host "  [INFO] $msg" -ForegroundColor Gray }
function Write-ERR([string]$msg)  { Write-Host "  [ERR]  $msg" -ForegroundColor Red }

Write-Host ""
Write-Host "  BasketIQ — Portable Environment Setup" -ForegroundColor Green
Write-Host "  Project Root: $ROOT" -ForegroundColor DarkGreen

# 1. Check Prerequisites
Write-Header "1. Checking required tools"

$pythonCmd = $null
foreach ($cand in @("python", "py")) {
    $found = Get-Command $cand -ErrorAction SilentlyContinue
    if ($found) {
        try {
            $ver = & $cand --version 2>&1
            if ($ver -match "Python 3\.(1[1-9]|[2-9]\d)") {
                $pythonCmd = $cand
                Write-OK "Found $ver ($($found.Source))"
                break
            }
        } catch {}
    }
}
if (-not $pythonCmd) {
    Write-ERR "Python 3.11+ is required and was not found on PATH. Install Python 3.11+ and retry."
    exit 1
}

foreach ($tool in @(
    @{ Name = "java"; Hint = "Java 21+ JDK" },
    @{ Name = "mvn";  Hint = "Apache Maven 3.9+" },
    @{ Name = "node"; Hint = "Node.js 18+ (verified on v22.14.0)" },
    @{ Name = "npm";  Hint = "npm 9+ (verified on 10.9.2)" }
)) {
    $cmd = Get-Command $tool.Name -ErrorAction SilentlyContinue
    if (-not $cmd) {
        Write-ERR "Missing '$($tool.Name)' ($($tool.Hint)) in PATH. Install it and retry."
        exit 1
    }
    Write-OK "Found $($tool.Name) ($($cmd.Source))"
}

# 2. Setup Python Virtual Environment
Write-Header "2. Setting up Python virtual environment (ai-service\.venv)"
$aiDir = Join-Path $ROOT "ai-service"
$venvDir = Join-Path $aiDir ".venv"
$venvPy = Join-Path $venvDir "Scripts\python.exe"

if (-not (Test-Path $venvPy)) {
    Write-INFO "Creating virtual environment at $venvDir..."
    & $pythonCmd -m venv $venvDir
    if ($LASTEXITCODE -ne 0 -or -not (Test-Path $venvPy)) {
        Write-ERR "Failed to create Python virtual environment."
        exit 1
    }
    Write-OK "Created ai-service\.venv"
} else {
    Write-OK "Existing ai-service\.venv detected"
}

Write-INFO "Installing Python dependencies from ai-service\requirements.txt..."
& $venvPy -m pip install --upgrade pip --quiet
& $venvPy -m pip install -r (Join-Path $aiDir "requirements.txt") --quiet
if ($LASTEXITCODE -ne 0) {
    Write-ERR "pip install failed for ai-service\requirements.txt."
    exit 1
}
Write-OK "Python dependencies installed"

# 3. Setup Frontend Node Dependencies (npm ci)
Write-Header "3. Installing frontend dependencies (npm ci)"
$feDir = Join-Path $ROOT "frontend"
Push-Location $feDir
try {
    & npm ci --no-audit --no-fund
    if ($LASTEXITCODE -ne 0) {
        Write-ERR "npm ci failed in $feDir."
        exit 1
    }
    Write-OK "Frontend dependencies installed via npm ci"
} finally {
    Pop-Location
}

# 4. Pre-compile Java Backend & Verify Maven Dependencies
if (-not $SkipBackendPrecompile) {
    Write-Header "4. Verifying Java backend dependencies (mvn test-compile)"
    $beDir = Join-Path $ROOT "backend"
    Push-Location $beDir
    try {
        & mvn test-compile -q
        if ($LASTEXITCODE -ne 0) {
            Write-ERR "Maven test-compile failed in $beDir."
            exit 1
        }
        Write-OK "Backend compiled and Maven dependencies resolved"
    } finally {
        Pop-Location
    }
}

Write-Host ""
Write-Host "  ===============================================================" -ForegroundColor Green
Write-Host "   Setup complete! Next step:" -ForegroundColor Green
Write-Host "     Quick Demo Mode (H2):  .\scripts\start_basketiq_local.ps1" -ForegroundColor Cyan
Write-Host "     MySQL Persistent Mode: .\scripts\start_basketiq_local.ps1 -Mode mysql" -ForegroundColor Cyan
Write-Host "  ===============================================================" -ForegroundColor Green
Write-Host ""
