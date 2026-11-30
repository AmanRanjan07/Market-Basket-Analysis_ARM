# Enhanced Market Basket Analysis Methodology

## 1. Motivation Beyond Traditional Support-Confidence-Lift Mining
Traditional MBA systems (`FP-Growth`, `ECLAT`, `Apriori`) rank candidate associations exclusively using aggregate corpus co-occurrence (`support`, `confidence`, `lift`). That formulation treats every shopper identically regardless of purchase history, ignores retail margin impact (`P`), overlooks temporal instability across shopping periods (`S`), treats staple obvious items identically to novel discoveries (`N`), and discards time-of-day context (`T`).

BasketIQ resolves these limitations without compromising frequent-pattern validity by separating **candidate eligibility** from **multi-objective ranking**:
1. **Strict Rule-Backed Candidate Pool:** Every recommendation in `enhanced_mba`, `traditional_mba`, and `cold_start_contextual` modes comes strictly from an antecedent-satisfied, singleton-consequent association rule generated from training transactions (`|B| = 1`, `X <= basket`, `B not in basket`, no self-loops).
2. **Non-Overlapping Confidence Integrity:** When multiple rules match the current basket toward the same target SKU `b`, candidate evidence picks a deterministic primary rule (sorted by `-confidence`, `-lift`, `-support`, `rule_id`) rather than naively summing overlapping rule confidences.
3. **Dataset Namespace Isolation:** Candidate generation strictly separates `basketiq:<sku>` products from `instacart:<id>` legacy items.
4. **6-Component Business Value Score (`BVS`):** Candidate items are scored across six bounded dimensions `[0, 1]` and aggregated transparently via renormalizable convex weights.

## 2. Explicit Scope & Provenance Honesty
- **Simulated vs Historical Data:** `basketiq_synthetic` contains simulated customer orders and `SYNTHETIC_DEMO` unit wholesale costs; `legacy_instacart` lacks timestamps and unit cost prices (`P`, `R`, `S` honestly marked `UNAVAILABLE`).
- **No Uncalibrated Performance Claims:** Weight configurations represent documented, inspectable retail policy profiles (`balanced`, `relevance_oriented`, `business_oriented`, `discovery_oriented`), analyzed empirically via chronological internal sub-validation inside training orders (`6,096` sub-train / `1,524` sub-val).
