# ============================================================
# BasketIQ Local Stop Script (Windows PowerShell)
# Safely stops ONLY verified BasketIQ-owned processes
# ============================================================
# Usage:  .\scripts\stop_basketiq_local.ps1
# ============================================================

$ErrorActionPreference = "Continue"
$ROOT = Split-Path -Parent $PSScriptRoot
$PIDS_FILE = Join-Path $ROOT ".basketiq_pids.json"

function Write-OK([string]$msg)   { Write-Host "  [OK]   $msg" -ForegroundColor Green }
function Write-INFO([string]$msg) { Write-Host "  [INFO] $msg" -ForegroundColor Gray }
function Write-ERR([string]$msg)  { Write-Host "  [ERR]  $msg" -ForegroundColor Red }

$PROTECTED_SYSTEM_NAMES = @(
    "system", "idle", "smss", "csrss", "wininit", "services",
    "lsass", "svchost", "winlogon", "explorer", "dwm", "fontdrvhost"
)

function Get-ProcessInfo([int]$ProcessId) {
    return Get-CimInstance Win32_Process -Filter "ProcessId = $ProcessId" -ErrorAction SilentlyContinue
}

function Test-BasketIQOwnedProcess {
    param(
        [int]$ProcessId,
        [Nullable[DateTime]]$ExpectedAfter = $null
    )
    if ($ProcessId -le 4) { return $false }
    $wmi = Get-ProcessInfo -ProcessId $ProcessId
    if (-not $wmi) { return $false }

    $procName = ([string]$wmi.Name).ToLowerInvariant() -replace "\.exe$", ""
    if ($PROTECTED_SYSTEM_NAMES -contains $procName) {
        return $false
    }

    if ($ExpectedAfter -and $wmi.CreationDate) {
        try {
            $created = [DateTime]$wmi.CreationDate
            # If process was created well before the recorded launch timestamp, PID is stale/reused
            if ($created -lt $ExpectedAfter.Value.AddMinutes(-2)) {
                return $false
            }
        } catch {}
    }

    $cmd = [string]$wmi.CommandLine
    $exe = [string]$wmi.ExecutablePath
    $rootEscaped = [Regex]::Escape($ROOT)
    return (
        $cmd -match $rootEscaped -or
        $cmd -match "mba1" -or
        $cmd -match "SmartGroceryApplication" -or
        $cmd -match "smart-grocery" -or
        $cmd -match "uvicorn\s+main:app" -or
        ($cmd -match "vite" -and $cmd -match "5173") -or
        $exe -match $rootEscaped -or
        $exe -match "mba1"
    )
}

function Stop-VerifiedProcessTree {
    param(
        [int]$ParentPid,
        [Nullable[DateTime]]$ParentCreated = $null,
        [bool]$IsVerifiedParent = $false
    )
    $wmi = Get-ProcessInfo -ProcessId $ParentPid
    if (-not $wmi) { return $false }

    $procName = ([string]$wmi.Name).ToLowerInvariant() -replace "\.exe$", ""
    if ($PROTECTED_SYSTEM_NAMES -contains $procName) {
        Write-INFO "Refusing to stop protected system process $ParentPid ($($wmi.Name))"
        return $false
    }

    if (-not $IsVerifiedParent) {
        if (-not (Test-BasketIQOwnedProcess -ProcessId $ParentPid -ExpectedAfter $ParentCreated)) {
            Write-INFO "Ignoring stale or non-BasketIQ PID $ParentPid ($($wmi.Name))"
            return $false
        }
    }

    $thisCreated = if ($wmi.CreationDate) { [DateTime]$wmi.CreationDate } else { $null }
    $children = Get-CimInstance Win32_Process -ErrorAction SilentlyContinue | Where-Object { $_.ParentProcessId -eq $ParentPid }
    foreach ($child in $children) {
        $childCreated = if ($child.CreationDate) { [DateTime]$child.CreationDate } else { $null }
        # Validate child ownership by creation time >= parent creation time and non-system name
        $childValid = $true
        if ($thisCreated -and $childCreated -and ($childCreated -lt $thisCreated.AddSeconds(-2))) {
            $childValid = $false
        }
        if ($childValid) {
            Stop-VerifiedProcessTree -ParentPid ([int]$child.ProcessId) -ParentCreated $thisCreated -IsVerifiedParent $true | Out-Null
        }
    }

    $proc = Get-Process -Id $ParentPid -ErrorAction SilentlyContinue
    if ($proc) {
        Stop-Process -Id $ParentPid -Force -ErrorAction SilentlyContinue
        Write-OK "Stopped BasketIQ process $ParentPid ($($proc.Name))"
        return $true
    }
    return $false
}

Write-Host ""
Write-Host "  Stopping BasketIQ services..." -ForegroundColor Cyan
Write-Host ""

$stoppedAny = $false

# 1. Inspect tracked PIDs from .basketiq_pids.json — NEVER kill without identity & timestamp verification
if (Test-Path $PIDS_FILE) {
    try {
        $state = Get-Content $PIDS_FILE -Raw | ConvertFrom-Json
        $expectedStart = $null
        if ($state.StartedAt) {
            try { $expectedStart = [DateTime]::Parse($state.StartedAt) } catch {}
        }
        foreach ($pidVal in @($state.AIProcessId, $state.BootProcessId, $state.ViteProcessId)) {
            if ($pidVal) {
                if (Stop-VerifiedProcessTree -ParentPid ([int]$pidVal) -ParentCreated $expectedStart) {
                    $stoppedAny = $true
                }
            }
        }
        Remove-Item $PIDS_FILE -Force -ErrorAction SilentlyContinue
    } catch {
        Write-INFO "Discarding unreadable $PIDS_FILE"
        Remove-Item $PIDS_FILE -Force -ErrorAction SilentlyContinue
    }
}

# 2. Verify ports 8000, 8081, 5173 and stop ONLY BasketIQ-owned listeners
foreach ($port in @(8000, 8081, 5173)) {
    $conns = Get-NetTCPConnection -LocalPort $port -State Listen -ErrorAction SilentlyContinue
    foreach ($conn in $conns) {
        $ownerPid = [int]$conn.OwningProcess
        if (Test-BasketIQOwnedProcess -ProcessId $ownerPid) {
            if (Stop-VerifiedProcessTree -ParentPid $ownerPid) {
                $stoppedAny = $true
            }
        } else {
            Write-INFO "Skipping non-BasketIQ process PID $ownerPid on port $port"
        }
    }
}

if (-not $stoppedAny) {
    Write-INFO "No running BasketIQ services found."
}

Write-Host ""
Write-Host "  BasketIQ shutdown complete." -ForegroundColor Green
Write-Host ""
