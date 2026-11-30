# BasketIQ — Local Startup Guide

**Phase 10 | One-command startup for all three services**

---

> [!IMPORTANT]
> Run this on the machine where BasketIQ is installed.
> Requirements: Java 21, Maven 3.x, Node.js 18+, Python 3.11+.

---

## Quick start (Windows)

```powershell
.\scripts\start_basketiq_local.ps1
```

This single command will:
1. Check ports 8000, 8081, and 5173 are free
2. Start the FastAPI AI Service on port 8000
3. Start the Spring Boot backend on port 8081 (H2 test mode, 180 products seeded)
4. Start the Vite frontend on port 5173
5. Wait for all health checks to pass
6. Print the access URLs and admin credentials

**Stop all services:**
```powershell
.\scripts\stop_basketiq_local.ps1
```

---

## Quick start (Linux/macOS/Git Bash)

```bash
bash scripts/start_basketiq_local.sh
```

**Stop:**
```bash
bash scripts/stop_basketiq_local.sh
```

---

## Access URLs

| Service | URL |
|---------|-----|
| Storefront | http://localhost:5173 |
| Admin Dashboard | http://localhost:5173/admin |
| Backend API | http://localhost:8081 |
| AI Service | http://127.0.0.1:8000 |
| API Docs (Swagger) | http://127.0.0.1:8000/docs |
| H2 Console (test mode) | http://localhost:8081/h2-console |

---

## Admin credentials (H2 test mode only)

| Field | Value |
|-------|-------|
| Email | `admin.test@basketiq.local` |
| Password | `BasketIQ_Phase9_Test_Admin_2026!` |
| Mode | H2 in-memory (data resets on restart) |

---

## Manual startup (if scripts fail)

### 1. AI Service (FastAPI)
```powershell
Set-Location ai-service
$env:AI_INTERNAL_KEY='test-only-internal-service-secret-key'
$env:ASSISTANT_PROVIDER_MODE='mock'
.\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
```

### 2. Spring Boot Backend
```powershell
mvn -f backend/pom.xml spring-boot:run `
  "-Dspring-boot.run.arguments=--spring.profiles.active=test --app.catalogue.seed-on-startup=true --app.test-admin.seed-enabled=true --app.test-admin.email=admin.test@basketiq.local --app.test-admin.password=BasketIQ_Phase9_Test_Admin_2026!"
```

### 3. Vite Frontend
```powershell
Set-Location frontend
.\node_modules\.bin\vite.cmd --port 5173 --host localhost
```

---

## Startup order

> [!IMPORTANT]
> Services can be started in any order. The frontend polls the backend via HTTP — if the backend is slow, the UI will show loading states and retry. Start the AI service first for fastest cold start.

Recommended order: AI Service → Spring Boot → Vite

---

## Health check endpoints

| Service | Health URL | Expected response |
|---------|-----------|-------------------|
| AI Service | http://127.0.0.1:8000/health | `{"status":"UP","service":"BasketIQ AI Service"}` |
| Spring Boot | http://localhost:8081/api/categories | JSON array of categories |
| Vite | http://localhost:5173 | HTML page (200 OK) |

---

## Configuration notes

| Setting | Value | File |
|---------|-------|------|
| AI Provider | `mock` (no live Gemini calls) | `ASSISTANT_PROVIDER_MODE` env |
| Database | H2 in-memory (test profile) | `spring.profiles.active=test` |
| Internal auth | `test-only-internal-service-secret-key` | `AI_INTERNAL_KEY` env |
| Spring port | 8081 | `application-test.properties` |
| Vite port | 5173 | Vite CLI flag |

---

## Troubleshooting

### "Port already in use"
```powershell
# Find and kill process on a port (e.g., 8081)
Get-NetTCPConnection -LocalPort 8081 -State Listen | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force }
```

### "Java not found"
Install Java 21 from https://adoptium.net/

### "mvn not found"
Install Maven from https://maven.apache.org/download.cgi

### Spring Boot slow to start
Normal — it seeds 180 products into H2 on startup. Allow up to 60 seconds.

### No products in catalogue
Wait for Spring Boot to fully start (look for `Started SmartGroceryApplication` in logs).

---

## Offline projector demo

Before disconnecting from the internet:
```powershell
# Cache all API data for offline use
python scripts/prepare_offline_demo.py
```

See `docs/OFFLINE_DEMO_CHECKLIST.md` for the complete presenter guide.

---

*BasketIQ Phase 10 | KL University DSCI-07*
