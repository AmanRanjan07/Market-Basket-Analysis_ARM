# BasketIQ — Customer Relevance Feature Foundation (`relevance.py`)

**Module:** `ai-service/intelligence/relevance.py` (`compute_relevance_features`)  
**Phase Boundary:** Prepares normalized `[0, 1]` relevance components cleanly for Phase 6 Business Value Score (BVS) without performing final BVS recommendation ranking yet.

---

## 1. Feature Vector Per Candidate Product

| Feature Field | Range | Source | Missing / Cold-Start Behaviour |
| --- | --- | --- | --- |
| `product_affinity_norm` | `[0, 1]` | Customer's `decayed_frequency` for item | `0.0` if never purchased / `NO_HISTORY` |
| `category_affinity_norm` | `[0, 1]` | Customer's `basket_penetration` for item's aisle | `0.0` if aisle unseen / `NO_HISTORY` |
| `segment_preference_norm` | `[0, 1]` | `segment_penetration / max_segment_penetration` (or global training popularity fallback) | Derived from global training popularity when `NO_HISTORY` |
| `recency_signal_norm` | `[0, 1]` | Item `recency_decay_weight` (or `r_score / 5` fallback) | `0.0` if `NO_HISTORY` |
| `temporal_context_affinity_ratio` | Float $\ge 0$ or `null` | `temporal_product_affinity` for active period/DOW/season | `null`, `temporal_evidence_sufficient: false` |
| `illustrative_relevance_assumption` | `[0, 1]` | Initial linear blend (`0.40 prod + 0.30 cat + 0.20 seg + 0.10 rec`) | **Explicitly marked as initial engineering assumption** (not tuned BVS) |
