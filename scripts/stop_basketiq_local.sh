#!/usr/bin/env bash
# Stop ONLY BasketIQ-owned services started by start_basketiq_local.sh
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PIDS_FILE="$ROOT/.basketiq_pids"

if [ -f "$PIDS_FILE" ]; then
    read -r AI_PID BOOT_PID VITE_PID < "$PIDS_FILE" || true
    for pid in ${AI_PID:-} ${BOOT_PID:-} ${VITE_PID:-}; do
        if kill -0 "$pid" 2>/dev/null; then
            pkill -P "$pid" 2>/dev/null || true
            kill "$pid" 2>/dev/null && echo "  [OK] Stopped BasketIQ PID $pid" || true
        fi
    done
    rm -f "$PIDS_FILE"
else
    echo "  [INFO] No .basketiq_pids file found; nothing tracked to stop."
fi
echo ""
echo "  BasketIQ shutdown complete."
