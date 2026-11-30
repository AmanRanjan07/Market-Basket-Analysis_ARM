# BasketIQ — Local Development & Verification Setup

**Prerequisites:** Java 21, Maven 3.9+, Node.js 20+ & npm 10+, Python 3.11.9, MySQL 8.x (port `3306`).

---

## 1. Environment Configuration (Required Variables, No Secrets Stored)

Create ignored local `.env` files (or export shell environment variables) using the `.env.example` templates. Never commit `.env` files.

- **Backend (`backend/.env` or PowerShell env before `mvn spring-boot:run`):**
  - `SPRING_DATASOURCE_URL`, `SPRING_DATASOURCE_USERNAME`, `SPRING_DATASOURCE_PASSWORD`
  - `JWT_SECRET` (must be >= 32 bytes, non-default)
  - `INTERNAL_SERVICE_SECRET` (must match `AI_INTERNAL_KEY`, >= 16 chars, non-default)
  - `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET`, `RAZORPAY_SIMULATION_ENABLED` (`false` when using real Razorpay keys)
  - `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `CORS_ALLOWED_ORIGINS`
- **AI Service (`ai-service/.env`):**
  - `AI_HOST=127.0.0.1`, `AI_PORT=8000`
  - `BACKEND_INTERNAL_URL=http://localhost:8081/api/internal`
  - `AI_INTERNAL_KEY` (must match backend `INTERNAL_SERVICE_SECRET`)
  - `AI_CORS_ALLOWED_ORIGINS=http://localhost:8081,http://127.0.0.1:8081`
  - `ALLOW_LEGACY_PICKLE_LOAD=false`
  - `GEMINI_API_KEY`, `GEMINI_MODEL=gemini-2.5-flash-lite`
  - `ASSISTANT_PROVIDER_MODE=auto` (`auto` | `gemini` | `mock` | `offline`) — use `mock` or `offline` for deterministic demos without calling external Gemini API.
- **Frontend (`frontend/.env` — public client values only):**
  - `VITE_API_BASE_URL=http://localhost:8081/api`
  - `VITE_RAZORPAY_KEY_ID` (public key ID or `rzp_test_placeholder`)
  - `VITE_GOOGLE_CLIENT_ID`

---

## 2. Python Virtual Environment Setup (`.venv`)

The fresh Python 3.11.9 virtual environment is located at `ai-service/.venv` (the legacy broken `ai-service/venv` was preserved untouched for safety and ignored by `.gitignore`).

To recreate or verify on Windows PowerShell:

```powershell
py -3.11 -m venv ai-service/.venv
ai-service/.venv/Scripts/python.exe -m pip install --upgrade pip
ai-service/.venv/Scripts/python.exe -m pip install -r ai-service/requirements.txt
```

Run Python tests (no live Gemini or pickle deserialization):

```powershell
ai-service/.venv/Scripts/python.exe -m pytest -v
```

---

## 3. Running Services Locally (3 Terminals)

1. **Spring Boot Backend (Port 8081):**
   ```powershell
   cd backend
   mvn spring-boot:run "-Dspring-boot.run.profiles=dev"
   ```
2. **Python FastAPI AI Service (Port 8000):**
   ```powershell
   cd ai-service
   .\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
   ```
3. **React Frontend (Port 5173):**
   ```powershell
   npm --prefix frontend run dev
   ```

---

## 4. Phase 3 Catalogue & Data Engineering Scripts

- **Rebuild 180-SKU Catalogue JSON & 190 SVG Assets + Manifest:**
  ```powershell
  python scripts/build_catalogue_and_assets.py
  ```
- **Run Phase 3 Data Pipeline (Dataset A Clean + Dataset C Generation & Clean + Quality Reports & Splits):**
  ```powershell
  ai-service/.venv/Scripts/python.exe scripts/run_phase3_pipeline.py
  ```
- **Preprocess Optional Public Research CSVs (`Dataset B`):**
  ```powershell
  ai-service/.venv/Scripts/python.exe scripts/download_kaggle_dataset.py --input-dir <local_csv_dir>
  ```
- **Run Spring Boot in Isolated `test` H2 Profile with 180-SKU Catalogue Seeded (No MySQL Creds Needed for Demo):**
  ```powershell
  mvn -f backend/pom.xml spring-boot:run "-Dspring-boot.run.profiles=test" "-Dspring-boot.run.arguments=--app.catalogue.seed-on-startup=true"
  ```
- **Run Phase 4 FP-Growth & ECLAT Mining, Parity, Benchmark, and Sensitivity Pipeline:**
  ```powershell
  ai-service/.venv/Scripts/python.exe scripts/run_phase4_mining.py --repetitions 3
  ```
- **Run Phase 5 Customer Profiling, RFM, K-Means Clustering, Temporal & Coverage Pipeline:**
  ```powershell
  ai-service/.venv/Scripts/python.exe scripts/run_phase5_intelligence.py
  ```
- **Run Phase 6 Enhanced MBA, BVS Fixtures, Chronological Sub-Validation (`6,096/1,524`), Ablation & Latency Pipeline:**
  ```powershell
  ai-service/.venv/Scripts/python.exe ai-service/scripts/run_phase6_enhanced_mba.py
  ```
- **Regenerate Phase 7 Studio SVG Packshots & Asset Manifest (`v2.0.0`):**
  ```powershell
  ai-service/.venv/Scripts/python.exe scripts/upgrade_phase7_imagery.py
  ```

---

## 5. Verification Commands

- **Backend Tests (`H2` isolated `test` profile, `59/59`):** `mvn -f backend/pom.xml test`
- **AI Service Tests (`81/81`):** `ai-service/.venv/Scripts/python.exe -m pytest ai-service/tests -v`
- **Phase 8 Offline Assistant Evaluation (`complianceRate=1.0`, `precision=1.0`, `recall=1.0`):**
  `ai-service/.venv/Scripts/python.exe -c "import sys, json; sys.path.insert(0, 'ai-service'); from assistant_engine.evaluation import run_phase8_evaluation; print(json.dumps(run_phase8_evaluation(), indent=2))"`
- **Phase 9 Held-Out Research Artifacts Verification (`FROZEN_BEFORE_HELD_OUT_TEST_ACCESS`):** Stored under `data/artifacts/phase9/` (`final_evaluation_results.json`, `statistical_uncertainty_results.json`, `ablation_study_results.json`, `multi_objective_pareto.json`).
- **Frontend Production Build:** `npm --prefix frontend run build` (`1,603` modules)

---

## Phase 10 — One-command Startup (Recommended)

> Added in Phase 10. This is the fastest way to start all services.

### Windows (PowerShell)
`powershell
# Start all services
.\scripts\start_basketiq_local.ps1

# Stop all services
.\scripts\stop_basketiq_local.ps1
`

### Linux/macOS/Git Bash
`ash
bash scripts/start_basketiq_local.sh
bash scripts/stop_basketiq_local.sh
`

See `docs/PHASE_10_STARTUP_GUIDE.md` for full details, troubleshooting, and manual startup commands.

### Offline projector demo
`powershell
# After services are running, cache all API data:
python scripts/prepare_offline_demo.py
`

See `docs/OFFLINE_DEMO_CHECKLIST.md` for the presenter guide.
