#!/usr/bin/env bash
# ============================================================
# BasketIQ Local Startup Script (bash — Linux/macOS/Git Bash)
# Phase 10.1 — One-command local startup (hardened)
# ============================================================
# Usage:  bash scripts/start_basketiq_local.sh
# Stop:   bash scripts/stop_basketiq_local.sh
# ============================================================

set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PIDS_FILE="$ROOT/.basketiq_pids"
LOGS_DIR="$ROOT/logs"

GREEN='\033[0;32m'; CYAN='\033[0;36m'; GRAY='\033[0;37m'; RED='\033[0;31m'; NC='\033[0m'
ok()   { echo -e "  ${GREEN}[OK]${NC}   $1"; }
info() { echo -e "  ${GRAY}[INFO]${NC} $1"; }
err()  { echo -e "  ${RED}[ERR]${NC}  $1"; }

echo ""
echo -e "${GREEN}  BasketIQ — Intelligent Indian Supermarket${NC}"
echo -e "${GRAY}  KL University | CSE-1 Batch 95 | DSCI-07${NC}"
echo ""

# ── Dependency checks ────────────────────────────────────────
for cmd in java mvn node curl; do
    if ! command -v "$cmd" &>/dev/null; then
        err "Missing required command '$cmd' in PATH."
        exit 1
    fi
    ok "Found $cmd"
done

if [ ! -x "$ROOT/ai-service/.venv/bin/python" ]; then
    err "Missing Python venv at $ROOT/ai-service/.venv/bin/python"
    exit 1
fi

# ── Repeated startup guard ───────────────────────────────────
if [ -f "$PIDS_FILE" ]; then
    read -r EXISTING_AI EXISTING_BOOT EXISTING_VITE < "$PIDS_FILE" || true
    for p in ${EXISTING_AI:-} ${EXISTING_BOOT:-} ${EXISTING_VITE:-}; do
        if kill -0 "$p" 2>/dev/null; then
            info "BasketIQ already appears to be running (PID $p active). Skipping duplicate launch."
            info "Run: bash scripts/stop_basketiq_local.sh"
            exit 0
        fi
    done
    rm -f "$PIDS_FILE"
fi

# ── Port check ───────────────────────────────────────────────
for port in 8000 8081 5173; do
    if command -v lsof &>/dev/null && lsof -i ":$port" -sTCP:LISTEN -t &>/dev/null 2>&1; then
        err "Port $port is already in use. Free it or run: bash scripts/stop_basketiq_local.sh"
        exit 1
    fi
    ok "Port $port is free"
done

mkdir -p "$LOGS_DIR"

# ── Start AI Service ─────────────────────────────────────────
echo -e "\n  ${CYAN}Starting AI Service (port 8000)...${NC}"
cd "$ROOT/ai-service"
AI_INTERNAL_KEY="${AI_INTERNAL_KEY:-test-only-internal-service-secret-key}" \
ASSISTANT_PROVIDER_MODE="${ASSISTANT_PROVIDER_MODE:-mock}" \
  ./.venv/bin/python -m uvicorn main:app --host 127.0.0.1 --port 8000 >"$LOGS_DIR/ai-service.out.log" 2>"$LOGS_DIR/ai-service.err.log" &
AI_PID=$!
ok "AI Service PID $AI_PID"

# ── Start Spring Boot ────────────────────────────────────────
echo -e "\n  ${CYAN}Starting Backend (port 8081)...${NC}"
cd "$ROOT/backend"
ADMIN_EMAIL="${BASKETIQ_TEST_ADMIN_EMAIL:-admin.test@basketiq.local}"
ADMIN_PASS="${BASKETIQ_TEST_ADMIN_PASSWORD:-BasketIQ_Phase9_Test_Admin_2026!}"
mvn spring-boot:run \
  "-Dspring-boot.run.arguments=--spring.profiles.active=test --app.catalogue.seed-on-startup=true --app.test-admin.seed-enabled=true --app.test-admin.email=${ADMIN_EMAIL} --app.test-admin.password=${ADMIN_PASS}" \
  >"$LOGS_DIR/backend.out.log" 2>"$LOGS_DIR/backend.err.log" &
BOOT_PID=$!
ok "Backend PID $BOOT_PID"

# ── Start Vite ───────────────────────────────────────────────
echo -e "\n  ${CYAN}Starting Frontend (port 5173)...${NC}"
cd "$ROOT/frontend"
./node_modules/.bin/vite --port 5173 --host localhost >"$LOGS_DIR/frontend.out.log" 2>"$LOGS_DIR/frontend.err.log" &
VITE_PID=$!
ok "Vite PID $VITE_PID"

echo "$AI_PID $BOOT_PID $VITE_PID" > "$PIDS_FILE"

wait_healthy() {
    local url=$1 name=$2 max=${3:-90}
    local start=$SECONDS
    while (( SECONDS - start < max )); do
        if curl -sf "$url" &>/dev/null; then echo ""; ok "$name healthy"; return 0; fi
        printf "."; sleep 3
    done
    echo ""; err "$name did not become healthy in ${max}s"; return 1
}

echo -e "\n  ${CYAN}Waiting for services...${NC}"
printf "  AI Service "; wait_healthy "http://127.0.0.1:8000/health" "AI Service" 60
printf "  Backend    "; wait_healthy "http://localhost:8081/api/categories" "Backend" 120
printf "  Frontend   "; wait_healthy "http://localhost:5173" "Frontend" 30

# ── Summary (no credentials printed) ─────────────────────────
echo ""
echo -e "  ${GREEN}===============================================${NC}"
echo -e "  ${GREEN} BasketIQ is running!${NC}"
echo -e "  ${GREEN}===============================================${NC}"
echo ""
echo -e "  Storefront   ${CYAN}->  http://localhost:5173${NC}"
echo -e "  Backend API  ${CYAN}->  http://localhost:8081${NC}"
echo -e "  AI Service   ${CYAN}->  http://127.0.0.1:8000${NC}"
echo -e "  Admin Panel  ${CYAN}->  http://localhost:5173/admin${NC}"
echo ""
echo -e "  Stop:   ${GRAY}bash scripts/stop_basketiq_local.sh${NC}"
echo ""
