# BasketIQ — Versioned Association-Rule Artifact Schema (`v4.0.0`)

**Module:** `ai-service/mining/artifacts.py`  
**Schema Version:** `4.0.0` (`PHASE4_SCHEMA_VERSION`)  
**Storage Root:** `data/artifacts/phase4/<dataset_id>/` (legacy `data/artifacts/rules_v1.json` remains untouched and inactive)  

---

## 1. Directory Layout

```text
data/artifacts/phase4/
  basketiq_synthetic/
    fp_growth/{frequent_itemsets.json, association_rules.json, model_metadata.json}
    eclat/{frequent_itemsets.json, association_rules.json, model_metadata.json}
    algorithm_comparison.json
    threshold_analysis.json
  legacy_instacart/
    fp_growth/{frequent_itemsets.json, association_rules.json, model_metadata.json}
    eclat/{frequent_itemsets.json, association_rules.json, model_metadata.json}
    algorithm_comparison.json
    threshold_analysis.json
```

---

## 2. Integrity & Serialization Guarantees

- **Zero Pickle:** 100% transparent JSON written atomically via `.tmp` + `os.replace(...)`.
- **Finite Numeric Enforcement:** Serialized with `json.dumps(..., allow_nan=False)` and validated on both save and load (`is_valid_finite_number`); any `NaN` or `Infinity` raises `ArtifactValidationError`.
- **Metadata Provenance Fields (`model_metadata.json`):** `schema_version`, `dataset_id`, `provenance`, `is_synthetic`, `split_name`, `split_strategy`, `leakage_verified`, `input_dataset_hash`, `training_split_hash`, `algorithm`, `implementation`, `min_support`, `effective_min_support`, `effective_min_count`, `min_confidence`, `min_lift`, `max_itemset_length`, `max_antecedent_length`, `max_consequent_length`, `total_training_transactions`, `test_transactions_excluded`, `distinct_products`, `single_item_baskets`, `multi_item_baskets`, `avg_basket_size`, `frequent_itemset_count`, `frequent_itemsets_by_length`, `rule_count`, `total_rules_before_cap`, `rules_truncated`, `generated_at`, `dependency_versions`.
- **Path Safety:** Dataset and algorithm inputs pass `validate_dataset_id` / `validate_algorithm_name` plus `Path.relative_to(base)` checks preventing directory traversal.
