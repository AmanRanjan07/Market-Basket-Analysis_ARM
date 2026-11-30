# BasketIQ Phase 14.3 — Business Value Score & Explainable Recommendation Laboratory Report

**Institution:** KL University | **Department:** CSE-1 | **Batch:** 95 | **Use-Case ID:** DSCI-07  
**Project Title:** Market Basket Analysis and Association-Rule Mining (`BasketIQ — Smarter baskets. Better decisions.`)  
**Phase:** 14.3 — Business Value Score & Explainable Recommendation Laboratory  
**Date:** 2026-11-27

---

## 1. Executive Summary

Phase 14.3 upgrades the **BVS Simulator Lab** inside `/admin` into a fully transparent, interactive, projector-friendly **Business Value Score & Explainable Recommendation Laboratory** backed directly by `ai-service/enhanced_mba/` and `ai-service/research_eval/service.py`.

---

## 2. Verified Mathematical Model

Verified directly against [config.py](file:///c:/Users/91799/Desktop/mba1/ai-service/enhanced_mba/config.py) (`WEIGHT_PROFILES["balanced"]`):

$$\text{BVS} = 0.30\,A + 0.25\,R + 0.15\,P + 0.10\,S + 0.10\,N + 0.10\,T$$

- **Normalization & Clipping:** `A` (log-min-max support, clipped confidence, p95-capped positive log-lift), `R` (Bayesian shrinkage `n/(n+k)` for limited history; `NO_HISTORY` marked `UNAVAILABLE`), `P` (log-min-max unit profit + min-max gross margin ratio; missing cost price marked `UNAVAILABLE`, never `0.00`), `S` (cross-window CV stability), `N` (Laplace-smoothed `-log2(p)` + customer unfamiliarity), `T` (bounded `r/(r+1)` temporal affinity ratio).
- **Missing-Component Renormalization:** When any component is unavailable, its effective weight becomes `0.0000` and the remaining available components are proportionally renormalized via `w_eff[i] = w_cfg[i] / sum(w_cfg[available])`.

### Independent Recomputation Example (`BIQ-001, BIQ-018`, Cold-Start, `period:EVENING`)
For `#1 Pure Bilona Desi Cow Ghee — 500 ml` (`RULE-FPG-6C5235BE177F`):
- `A = 0.5660` (`w_eff = 0.4000` -> `0.2264`)
- `R = UNAVAILABLE` (`w_eff = 0.0000` -> `—`)
- `P = 0.6235` (`w_eff = 0.2000` -> `0.1247`)
- `S = 0.9351` (`w_eff = 0.1333` -> `0.1247`)
- `N = 0.2047` (`w_eff = 0.1333` -> `0.0273`)
- `T = 0.5958` (`w_eff = 0.1333` -> `0.0794`)
- **Sum:** `0.2264 + 0.1247 + 0.1247 + 0.0273 + 0.0794 = 0.5825` -> **`BVS100 = 58.25`**, matching backend output exactly.

---

## 3. Files Added / Updated

| Layer | File | Purpose |
| :--- | :--- | :--- |
| **Python Service** | [service.py](file:///c:/Users/91799/Desktop/mba1/ai-service/research_eval/service.py), [main.py](file:///c:/Users/91799/Desktop/mba1/ai-service/main.py) | Enriched `simulate_bvs_lab` with `ruleDetails` (exact integer counts), `configuredWeights`, `defaultFormula`, and `imageUrl`; added `GET /analytics/bvs-lab/context-options` |
| **Spring Boot Proxy** | [AdminAnalyticsController.java](file:///c:/Users/91799/Desktop/mba1/backend/src/main/java/com/smartgrocery/admin/AdminAnalyticsController.java) | Added `@PreAuthorize("hasRole('ADMIN')")` `GET /api/admin/analytics/bvs-lab/context-options` |
| **Frontend UI** | [BvsLaboratoryTab.jsx](file:///c:/Users/91799/Desktop/mba1/frontend/src/components/analytics/BvsLaboratoryTab.jsx) | Interactive basket/customer/context/preset/Top-K controls, non-negative weight sliders with validation & reset, product thumbnails, 6-component Mathematical Audit Table, Association Rule Inspector with substituted counts, Personalization Comparison, Time & Stability Experiments |
| **Tests** | [test_phase14_3_bvs_lab.py](file:///c:/Users/91799/Desktop/mba1/ai-service/tests/test_phase14_3_bvs_lab.py) | Independent BVS recomputation, UCI unavailable profitability renormalization, weight-shift determinism, invalid context & no-rule handling |

---

## 4. Verification Summary

- **Python `pytest`:** **105 passed, 0 failed** (`30.02s`).
- **Java `mvn test`:** **70 passed, 0 failed**.
- **Frontend `vite build`:** **1,606 modules** built cleanly (`16.70s`).
- **Frozen Artifacts:** All 5 frozen Phase 9 / dataset SHA-256 hashes verified unchanged.
- **Browser E2E (`http://localhost:5173/admin` -> `BVS Simulator Lab`):**
  - Desktop (`1920×1080`): Verified `basketiq_synthetic` side-by-side Traditional vs Enhanced ranking with `.webp` thumbnails, RadarPolygon, ContributionWaterfall, Mathematical Audit Table, Association Rule Inspector (`136 / 7620 = 1.78%`, `136 / 479 = 28.4%`, `4.714x`), Personalization Comparison (`NO_HISTORY` vs `ESTABLISHED_HISTORY`), Time Context Comparison (`period:MORNING` vs `period:EVENING`), Stability Highlights, and `uci_online_retail_ii` `Est. Margin (P) = UNAVAILABLE` with zero console or network errors.
  - Mobile (`390×844`): Verified clean responsive stacking with zero page overflow.
  - Evidence screenshots: `C:\Users\91799\.gemini\antigravity\brain\137ef12e-7b27-4918-bd0b-df7b1f9878ff\browser_sandbox\screenshots\step_25_shot_1.png` through `step_25_shot_4.png`.
