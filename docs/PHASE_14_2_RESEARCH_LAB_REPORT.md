# BasketIQ Phase 14.2 — Interactive Market Basket Analysis Research Lab Report

**Institution:** KL University | **Department:** CSE-1 | **Batch:** 95 | **Use-Case ID:** DSCI-07  
**Project Title:** Market Basket Analysis and Association-Rule Mining (`BasketIQ — Smarter baskets. Better decisions.`)  
**Phase:** 14.2 — Interactive MBA Research Lab (Stages A–G)  
**Date:** 2026-11-27

---

## 1. Executive Summary

Phase 14.2 delivers a unified, RBAC-protected **Interactive Market Basket Analysis Research Lab (Stages A–G)** inside `/admin` (`Interactive MBA Lab (A-G)`), allowing faculty evaluators and analysts to execute the complete data mining and recommendation pipeline interactively on built-in corpora, a deterministic 30-row classroom demo dataset, or user-uploaded CSV files — while keeping frozen Phase 9 evaluation artifacts and active operational models strictly isolated.

---

## 2. Architecture & Files Added / Updated

| Layer | File | Purpose |
| :--- | :--- | :--- |
| **Python AI Engine** | [research_lab.py](file:///c:/Users/91799/Desktop/mba1/ai-service/research_lab.py) | Isolated session workspace (`data/exploratory_runs/<session_id>/`), CSV upload bounds (`5 MB` / `50,000` rows), explicit column mapping, Stage B preprocessing (overlapping vs unique removals), Stage C EDA, Stage D FP-Growth & ECLAT execution + parity, Stage E customer/temporal intelligence, Stage F `enhanced_mba` BVS scoring, Stage G manifest & CSV/JSON exports |
| **FastAPI Routes** | [main.py](file:///c:/Users/91799/Desktop/mba1/ai-service/main.py) | `GET /research-lab/template`, `POST /research-lab/inspect-csv`, `POST /research-lab/sessions`, `GET /research-lab/sessions/{id}/eda`, `POST /research-lab/sessions/{id}/mine`, `GET /research-lab/sessions/{id}/intelligence`, `POST /research-lab/sessions/{id}/recommend`, `GET /research-lab/sessions/{id}/export` (all protected by `verify_secret`) |
| **Spring Boot Proxy** | [AdminResearchLabController.java](file:///c:/Users/91799/Desktop/mba1/backend/src/main/java/com/smartgrocery/admin/AdminResearchLabController.java), [AiServiceProxy.java](file:///c:/Users/91799/Desktop/mba1/backend/src/main/java/com/smartgrocery/ai/AiServiceProxy.java) | `@PreAuthorize("hasRole('ADMIN')")` endpoints under `/api/admin/research-lab/**` with upload size enforcement and session/export allowlists |
| **Frontend UI** | [ResearchLabTab.jsx](file:///c:/Users/91799/Desktop/mba1/frontend/src/components/analytics/ResearchLabTab.jsx), [AdminDashboardPage.jsx](file:///c:/Users/91799/Desktop/mba1/frontend/src/pages/AdminDashboardPage.jsx) | Unified Stages A–G stepper in BasketIQ palette (`#10271F`, `#A3E635`, `#FAFAF5`, `#18201B`) |
| **Acceptance Tests** | [test_phase14_2_research_lab.py](file:///c:/Users/91799/Desktop/mba1/ai-service/tests/test_phase14_2_research_lab.py), [AdminResearchLabControllerTest.java](file:///c:/Users/91799/Desktop/mba1/backend/src/test/java/com/smartgrocery/admin/AdminResearchLabControllerTest.java) | End-to-end Stages A–G, hand-calculated support/confidence/lift fixture, zero-synthetic-imputation check, error bounds, RBAC enforcement |

---

## 3. Stages A–G Capabilities & Academic Alignment (O1–O5, REQ-F01–REQ-F12)

- **Stage A (Dataset Selection & Upload):** Supports `classroom_demo`, `basketiq_synthetic`, `legacy_instacart`, `uci_online_retail_ii`, and custom CSV uploads with downloadable CSV template, header detection, 5-row preview, and explicit column mapping. Missing optional columns (`customer_id`, `unit_price`, `cost_price`, `timestamp`) are never synthetically invented.
- **Stage B (Data Quality & Preprocessing):** Reports missing values by column, duplicate rows/intra-order items, cancelled/excluded statuses, invalid quantities/negative prices, overlapping anomaly flags vs uniquely removed rows, raw vs cleaned 15-row previews, and downloadable cleaned CSV + JSON summary.
- **Stage C (EDA):** Computes top frequent products, basket size distribution, and availability-aware customer, temporal, and revenue/margin dimensions.
- **Stage D (Interactive Association Rule Mining):** Reuses `ai-service/mining/fp_growth.py`, `eclat.py`, and `association_rules.py` with configurable `min_support`, `min_confidence`, `min_lift`, `max_itemset_size`, and `max_antecedent_size`, real measured runtimes, searchable/sortable tables, and exact FP-Growth vs ECLAT parity checking.
- **Stage E (Customer & Temporal Intelligence):** Computes RFM/tier segmentation (`Champions`, `Loyal`, `Occasional`) and temporal period breakdowns (`MORNING`, `AFTERNOON`, `EVENING`, `NIGHT`) with one-click profile selection for Stage F.
- **Stage F (Traditional vs Enhanced BVS Lab):** Reuses `ai-service/enhanced_mba/` component scorers (`association_strength`, `customer_relevance`, `profitability`, `novelty`, `temporal_relevance`, `compute_composite_bvs`) directly — zero duplicate frontend scoring formula — showing Traditional vs BVS rank deltas and component breakdowns.
- **Stage G (Export & Reproducibility):** Exports `cleaned_csv`, `preprocessing_json`, `itemsets_csv`, `rules_csv`, `recommendations_json`, and `manifest_json` with SHA-256 dataset fingerprint and `EXPLORATORY_ISOLATED_FROM_FROZEN_AND_OPERATIONAL` policy.

---

## 4. Verification Summary

- **Python `pytest` (`ai-service/tests`):** **102 passed, 0 failed** (`21.83s`), including all existing Phase 3–12 tests plus new Phase 14.2 tests (`test_classroom_demo_end_to_end_stages_a_through_g`, `test_hand_calculated_fixture_exact_support_confidence_lift_and_no_synthetic_imputation`, `test_error_bounds_empty_oversized_norules_and_traversal`).
- **Java `mvn test`:** **70 passed, 0 failed** (including `AdminResearchLabControllerTest` verifying `403` on unauthenticated & `ROLE_USER` requests and `400` on empty CSV upload).
- **Frontend `vite build`:** Clean build (`1,606` modules transformed).
- **Frozen Artifact Integrity:** Verified SHA-256 hashes of all 5 frozen baseline artifacts remain identical.
- **Live Browser E2E (`http://localhost:5173/admin`):**
  - Desktop (`1920×1080`): Verified full Stages A–G flow on `classroom_demo` (`30` raw rows -> `27` cleaned rows, `12` clean baskets, `15` itemsets & `15` rules with FP-Growth vs ECLAT `EXACT MATCH`, `BIQ-001` BVS recommendations `#1 GreenLeaf Organic Toor Dal` `47.33/100` & `#2 GoldenDrop Cold-Pressed Mustard Oil` `43.42/100`, and Stage G SHA-256 + 6 exports). Zero console or network errors.
  - Mobile (`390×844`): Stages A–F verified clean; fixed horizontal overflow on the 64-character Stage G SHA-256 fingerprint using `break-all` and `min-w-0` wrapping.
