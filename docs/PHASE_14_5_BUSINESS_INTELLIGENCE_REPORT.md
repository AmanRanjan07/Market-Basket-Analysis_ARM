# BasketIQ Phase 14.5 — Retail Business Intelligence & Scientific Evaluation Reconciliation Report

**Institution:** KL University | **Department:** CSE-1 | **Batch:** 95 | **Use-Case ID:** DSCI-07  
**Project Title:** Market Basket Analysis and Association-Rule Mining (`BasketIQ — Smarter baskets. Better decisions.`)  
**Phase:** 14.5 — Business Intelligence & Tri-Dataset Scientific Evaluation Reconciliation  
**Date:** 2026-11-28

---

## 1. Audit of Existing vs Missing Phase 14.5 Capabilities

| Capability | Status Prior to 14.5 Recovery | Action Taken |
| :--- | :--- | :--- |
| Retail BI & Transaction/Basket Overview | **Already Existed** (`OverviewTab.jsx`, `DataIntelligenceTab.jsx`) | Verified & reused |
| Product Association Network Graph (Hyperedges) | **Already Existed** (`AssociationMiningTab.jsx`) | Verified (`32 of 138` rules, zoom/filters) |
| Frequent Itemsets & FP-Growth vs ECLAT Parity | **Already Existed** (`AssociationMiningTab.jsx`, `ResearchLabTab.jsx`) | Verified (`100%` parity, `~11x` ECLAT speedup) |
| Customer Segmentation & Temporal Patterns | **Already Existed** (`CustomerIntelligenceTab.jsx`, `TemporalIntelligenceTab.jsx`) | Verified & reused |
| Relationship Stability, Novelty, Margin & Strategy Comparison | **Already Existed** (`BvsLaboratoryTab.jsx`) | Verified (`UNAVAILABLE` margin on UCI) |
| Tri-Dataset Frozen Scientific Evaluation (HR@5, NDCG@5, CIs, Ablation, Pareto) | **Already Existed** (`ResearchEvaluationTab.jsx`) | Verified across `basketiq_synthetic`, `legacy_instacart`, `uci_online_retail_ii` |
| **Support–Confidence–Lift Scatter Visualization** | **Missing** | **Implemented** in [AssociationMiningTab.jsx](file:///c:/Users/91799/Desktop/mba1/frontend/src/components/analytics/AssociationMiningTab.jsx) reusing `ScatterPlot` |
| **Actionable Cross-Selling Opportunities Panel** | **Missing** | **Implemented** in [AssociationMiningTab.jsx](file:///c:/Users/91799/Desktop/mba1/frontend/src/components/analytics/AssociationMiningTab.jsx) with click-to-derive formula drilldown |

---

## 2. Tri-Dataset Frozen Scientific Evaluation Summary

- **Dataset C (`basketiq_synthetic`, 9,525 orders, 180 SKUs, INR ₹):**
  - `Traditional FP-Growth (0.005)`: `HR@5 = 0.2873`, `NDCG@5 = 0.1763`, `Est. Margin = 25.06%`, `Novelty = 0.5263`.
  - `Enhanced Balanced (0.005)`: `HR@5 = 0.3027` (`+5.34%`, `p = 0.0570`), `NDCG@5 = 0.1848`, `Est. Margin = 26.67%` (`+1.46 pp`, `p = 0.0005`), `Novelty = 0.5446` (`+3.15%`, `p = 0.0005`).
  - `Association + Stability (0.005)`: `HR@5 = 0.3123` (`+8.70%`, `p = 0.0005`).
- **Dataset B (`uci_online_retail_ii`, 39,516 clean invoices, 4,723 SKUs, GBP £):**
  - `Profitability`: Explicitly marked **`UNAVAILABLE`** (no wholesale cost data).
  - `Traditional (0.015)`: `HR@5 = 0.0634` vs `Popularity = 0.0228` (`2.78x`); renormalized `Enhanced Balanced` `HR@5 = 0.0611` (`p = 0.041`, preserved openly as a negative/boundary finding).
- **Dataset A (`legacy_instacart`, 300 orders, 30 dense SKUs):**
  - Calendar timestamps & cost prices marked unavailable; retained for structural parity.

---

## 3. Verification Results

- **Python `pytest`:** `105 passed, 0 failed` (`32.22s`).
- **Java `mvn test`:** `73 passed, 0 failed`.
- **Frontend `vite build`:** `1,606` modules built cleanly (`10.09s`).
- **Offline Demo Package:** `28/28` snapshots refreshed via `prepare_offline_demo.py`.
- **Frozen Artifact Integrity:** All 5 frozen Phase 9 / dataset SHA-256 hashes verified unchanged.
- **Browser E2E (`1920×1080` & `390×844`):**
  - Verified `Support–Confidence–Lift Distribution` scatter plot (`Lift >= 2.0x` highlighted in lime), `Actionable Cross-Selling Opportunities` (e.g., `Bikaneri Crispy Bhujia -> Original Glucose Energy Biscuits` `6.52x`, `Crispy Salted Tea Crackers -> Crispy Cardamom Tea Rusk` `6.42x` clicking through to `RULE-FPG-265F637CC22D`), `Association Network Graph`, and tri-dataset `Research Evaluation` with zero console or network errors.
