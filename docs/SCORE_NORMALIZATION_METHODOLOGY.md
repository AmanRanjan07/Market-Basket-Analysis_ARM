# Score Normalization Methodology

Implemented in [normalization.py](file:///c:/Users/91799/Desktop/mba1/ai-service/enhanced_mba/normalization.py).

## 1. Training-Only Fit & Leakage Prevention
All normalization minimums, maximums, and 95th percentile caps are fitted strictly on training artifacts (and strictly on `6,096` sub-train orders during sub-validation experiments), persisted inside `normalization_parameters.json`. Validation/inference queries apply frozen training bounds without refitting on future observations.

## 2. Guards & Edge Cases
- **Finiteness Guard (`ensure_finite`):** Explicitly raises `ValueError` on `NaN`, `+inf`, or `-inf`; JSON serializers enforce `allow_nan = False`.
- **Constant Range Safety:** When `max_val == min_val`, `apply_minmax` returns `constant_default = 0.50` cleanly instead of dividing by zero.
- **Bounded Output:** All normalized component values pass through `clip01` ensuring $s_k \in [0, 1]$.

## 3. Fitted Training Bounds Summary (`basketiq_synthetic`, `7,620` orders)
| Parameter Group | Sub-Feature | Transform | Fitted Bounds / Cap | Count |
|---|---|---|---|---|
| Association Strength `A` | `support` | `log1p` + min-max | `[0.010054, 0.026164]` (log-transformed) | `164` rules |
| Association Strength `A` | `lift - 1` | `log1p` + `p95` cap | `upper_cap = 4.664112` (excess below `1.0 -> 0.0`) | `164` rules |
| Profitability `P` | `unit_profit` (₹) | `log1p` + `p95` cap + min-max | `[1.504077, 4.095171]` (log space) | `180` SKUs |
| Profitability `P` | `margin_ratio` | linear min-max | `[0.136842, 0.360000]` | `180` SKUs |
