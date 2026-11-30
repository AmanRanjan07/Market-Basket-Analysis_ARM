# Phase 6 Enhanced MBA Artifact Schema (`v6.0.0`)

All Phase 6 artifacts reside under `data/artifacts/phase6/{dataset_id}/` (`basketiq_synthetic` and `legacy_instacart`), serialized strictly via atomic JSON writes (`allow_nan = False`, zero pickle files anywhere).

## Artifact Manifest
| Filename | Purpose | Key Top-Level Fields |
|---|---|---|
| `scoring_config.json` | Weight profiles & hyperparameters | `schema_version`, `weight_profiles`, `hyperparameters`, `methodology_note` |
| `normalization_parameters.json` | Fitted training-only bounds & p95 caps | `fitted_on`, `parameters.{association_strength, profitability}` |
| `association_strength.json` | Pre-scored `A` across training rules | `rule_count`, `sub_weights`, `rules[]` |
| `profitability_features.json` | Admin-only unit profit & margin features (`SYNTHETIC_DEMO` / `UNAVAILABLE`) | `provenance`, `available_count`, `admin_only_restriction`, `products[]` |
| `rule_stability.json` | 4-window chronological rule persistence metrics | `available`, `total_windows`, `rules_with_valid_stability`, `summary`, `by_rule_id{}` |
| `product_novelty.json` | Laplace-smoothed global self-information | `total_training_transactions`, `vocabulary_size`, `laplace_alpha`, `by_product_id{}` |
| `temporal_relevance_metadata.json` | Phase 5 context inventory & rational map formula | `available_product_affinities`, `available_rule_contexts`, `transform` |
| `component_availability.json` | Dataset capability matrix across A, R, P, S, N, T | `components{A..T}` |
| `validation_results.json` | Internal `6,096/1,524` sub-validation (`0.01` & `0.005`) | `validation_scope`, `split_metadata`, `by_min_support{}` |
| `ablation_results.json` | Incremental & leave-one-out component metrics | `validation_scope`, `split_metadata`, `by_min_support{}` |
| `weight_sensitivity_results.json` | 4 named weight profiles comparison & Jaccard overlap | `weight_profiles`, `by_min_support{}` |
| `model_metadata.json` | Root provenance, fixtures, dependency versions & latency | `schema_version`, `input_dataset_hash`, `training_split_hash`, `held_out_test_set_status`, `fixture_verification`, `latency_benchmarks` |
