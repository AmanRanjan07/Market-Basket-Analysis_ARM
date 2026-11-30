# BasketIQ — Customer Intelligence Artifact Schema (`v5.0.0`)

**Module:** `ai-service/intelligence/artifacts.py`  
**Root Directory:** `data/artifacts/phase5/<dataset_id>/` (`basketiq_synthetic/`, `legacy_instacart/`)  
**Zero Pickle Guarantee:** All numeric arrays, scaler means/scales, K-Means centroids, and boundary specs use atomic UTF-8 JSON (`allow_nan=False`) and CSV.

---

## 1. Artifact Inventory (`schema_version = "5.0.0"`)

- `customer_profiles.json` — Pseudonymous behavioural summaries & history tiers
- `rfm_features.csv` & `rfm_segments.json` — Training R/F/M features, segment summaries, and RFM vs K-Means comparison
- `rfm_scoring_boundaries.json` — Empirical quantile edges and non-overlapping segment rule definitions
- `clustering_features.csv`, `clustering_model.json`, `cluster_assignments.json`, `cluster_profiles.json`, `clustering_evaluation.json` — Scaler arrays, JSON centroids, $K=2..8$ stability/validity scores
- `customer_product_affinity.json`, `customer_category_affinity.json`, `segment_product_affinity.json`
- `temporal_profiles.json`, `temporal_product_affinity.json`, `temporal_rule_contexts.json`
- `demo_customer_profiles.json` — Isolated computed synthetic archetypes for live demonstration
- `coverage_investigation.json` (`basketiq_synthetic`) — Internal chronological sub-validation threshold coverage comparison
- `model_metadata.json` — Provenance, SHA-256 dataset/split hashes, cutoff timestamp, artifact byte sizes, dependency versions, and missing-feature limitations
