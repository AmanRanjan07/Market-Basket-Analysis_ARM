# BasketIQ Phase 8 — Test & Verification Report (`docs/TEST_REPORT_PHASE_8.md`)

**Date:** 2026-11-26  
**Scope:** Automated Python (`pytest`), Spring Boot (`mvn test` / H2 `test`), Vite frontend build (`npm run build`), bundle secret scan, offline assistant evaluation fixtures, and live isolated Playwright verification (`Journeys A–H`).  
**External API Safeguards:** All automated and browser runs executed with mocked/offline Gemini providers (`ASSISTANT_PROVIDER_MODE=mock`); zero live paid Gemini API calls or real Razorpay transactions occurred.

---

## 1. Automated Verification Summary

| Suite | Scope | Executed Command | Observed Result |
|---|---|---|---|
| Python AI Service (`pytest`) | Phases 3–6 regressions (56 tests) + Phase 8 matching, units, budget, security, MBA, rice comparison & Gemini schema coercion (13 tests) | `ai-service/.venv/Scripts/pytest.exe ai-service/tests -v` | **`69 passed, 0 failed`** (`20.84s`) |
| Spring Boot Backend (`mvn test`) | Auth, Cart, Orders, Razorpay, Security, Phases 3–6 (52 tests) + `Phase8AssistantIntegrationTest` (4 tests) | `mvn -f backend/pom.xml test` | **`56 passed, 0 failed, 0 errors, 0 skipped`** (`50.541s`) |
| Offline Phase 8 Evaluation | `data/eval/phase8_assistant_fixtures.json` (12 matching + 5 conversation/security cases over 180 SKUs) | `run_phase8_evaluation()` | **Precision `1.0` (`7/7`), Recall `1.0` (`7/7`), Compliance `1.0` (`5/5`)** |
| Frontend Production Build | React + Tailwind + `AiAssistantDrawer` + `assistant/*` modules | `npm --prefix frontend run build` | **`1,596` modules**, `dist/assets/index-DKtBUKQV.js` (`460.75 kB`), `0` bundle secrets |
| Live Browser Verification (Mock & Phase 8.1 Gemini) | `1366x768`, `1920x1080`, `768x1024`, `390x844` across Journeys A–H (Mock) + Max-3 Live Gemini Calls (Phase 8.1) | Playwright `browser` subagent | End-to-end verified; Test C executed cleanly under live `gemini-2.5-flash-lite` (`2582.1 ms`); screenshots saved in `docs/verification/phase8-live/` |

---

## 2. Raw Dataset & Environment Integrity
- `data/raw/orders.csv` SHA-256: `607FC18F318E2AC401A53C827EF4E4900FFD38C88E40D7BFE85217E0ED8B105B` (preserved).
- `data/raw/products.csv` SHA-256: `C80811086EE7328777CACC92427C0A1C200631925ECE3E0206690C966A9E0B8C` (preserved).
- Held-out Phase 9 test splits (`1,905` synthetic and `75` legacy test orders) untouched.
- Local `.env` files (`ai-service/.env`, `frontend/.env`) preserved untouched.
