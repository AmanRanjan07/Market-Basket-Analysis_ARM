# Composite Business Value Score (BVS) Methodology

The **Business Value Score (BVS)** integrates statistical rule strength with business, temporal, and customer context into a single reproducible index bounded in `[0, 1]` (or `[0, 100]` for UI presentation via `bvs_100 = round(100 * BVS, 2)`).

## 1. Six Dimensions of Retail Value
1. **Association Strength (`A`):** Measures statistical reliability of `X -> b` using support (log-scaled), confidence, and capped positive lift excess.
2. **Customer Relevance (`R`):** Captures individual shopper affinity from training purchase frequency, distinct-order category penetration, RFM segment popularity, and bounded recency decay—with Bayesian shrinkage for `LIMITED_HISTORY` and explicit `UNAVAILABLE` handling for `NO_HISTORY` cold-start shoppers.
3. **Estimated Profitability (`P`):** Combines log-normalized unit gross profit and unit gross margin ratio derived strictly from catalogue selling price and `costPrice` (with `SYNTHETIC_DEMO` / `ACTUAL` provenance, isolated strictly to internal/admin APIs).
4. **Association Stability (`S`):** Evaluates temporal persistence of rule `X -> b` across `4` equal-volume chronological training windows (`1,905` orders each in full synthetic training data).
5. **Discovery Novelty (`N`):** Computes Laplace-smoothed self-information `-log2(p_smooth(b))` combined with personal unfamiliarity when verified customer history exists.
6. **Temporal Relevance (`T`):** Incorporates `Asia/Kolkata` period/weekend contextual lift ratios mapped through `r / (r + 1)` so independence `r = 1.0` centers neutrally at `0.50`.

## 2. Core Principles
- **Independence:** Each component is computed by a single dedicated pure module under `ai-service/enhanced_mba/`.
- **Exact Reconciliation:** Every scored item in Admin comparison exposes raw score, configured weight, effective renormalized weight, and weighted contribution summing exactly to `BVS`.
- **Zero Fabrication:** Missing signals (`R` for guests, `P`/`S`/`T` for timestamp-less/cost-less legacy data) remain `None` / `unavailable = False` and trigger convex weight renormalization over observed dimensions.
