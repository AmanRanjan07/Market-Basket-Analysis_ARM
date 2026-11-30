# BVS Weight Configuration Specification

Defined and validated in [config.py](file:///c:/Users/91799/Desktop/mba1/ai-service/enhanced_mba/config.py) via `BVSWeightProfile`.

## 1. Named Weight Profiles (`sum == 1.0`, `w_k >= 0`)
All four profiles explicitly carry `is_calibrated_finding = False`, documenting them as **interpretable initial policy assumptions** rather than empirically optimal weights claimed without calibration.

| Profile Name | `w_A` | `w_R` | `w_P` | `w_S` | `w_N` | `w_T` | Intended Merchandising Emphasis |
|---|---|---|---|---|---|---|---|
| `balanced` | `0.30` | `0.25` | `0.15` | `0.10` | `0.10` | `0.10` | Multi-objective default balancing relevance, margin, stability, novelty, and context |
| `relevance_oriented` | `0.30` | `0.40` | `0.05` | `0.10` | `0.05` | `0.10` | Customer-first affinity prioritization for returning shoppers |
| `business_oriented` | `0.30` | `0.20` | `0.25` | `0.15` | `0.05` | `0.05` | Retail gross-margin & temporal stability priority (`admin` merchandising view) |
| `discovery_oriented` | `0.30` | `0.20` | `0.10` | `0.10` | `0.20` | `0.10` | Higher novelty weight encouraging cross-aisle product exploration |

## 2. Validation Constraints & Config Hashing
- Any custom runtime vector supplied to `/enhanced-mba/recommend` or `/enhanced-mba/compare` is validated via Pydantic: negative values or sums differing from `1.0` (`tol = 1e-6`) return HTTP `400`.
- Each profile emits a deterministic 16-character SHA-256 `weightConfigHash` for reproducibility tracking.
