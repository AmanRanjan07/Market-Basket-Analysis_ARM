# UCI Online Retail II — FP-Growth vs ECLAT Association Mining Report

## 1. Training Corpus Scope
Association rule mining ran strictly on the **`31,612` chronological training invoices** (`4,723` distinct SKUs). Because large 4,723-SKU catalogs exhibit much lower per-item relative support than 180-SKU groceries, threshold sensitivity was profiled before test access at `min_support ∈ {0.05, 0.03, 0.02, 0.015}` with `min_confidence ∈ {0.20, 0.30, 0.50}`, `min_lift = 1.0`, and `max_itemset_length = 3`.

## 2. Exact Mathematical Parity & Performance Benchmarks
Both primary research thresholds (`0.02` and `0.015`, `min_confidence = 0.20`) verified **100% Exact Parity** (`parity_passed = true`) between `mlxtend.frequent_patterns.fpgrowth` and BasketIQ's custom vertical TID-Set `ECLAT`:

| Metric | `min_support = 0.02` (`min_cnt=633`) | `min_support = 0.015` (`min_cnt=475`) |
|---|---:|---:|
| Frequent Itemsets (`FP-Growth == ECLAT`) | `335` (`267` L1, `68` L2) | `587` (`415` L1, `161` L2, `11` L3) |
| Association Rules (`FP-Growth == ECLAT`) | `123` (`43` SKUs) | `306` (`83` SKUs) |
| **Output Parity Verified** | **`100% Exact`** | **`100% Exact`** |
| Shared One-Hot/TID Encoding Time | `1.0731 s` | `1.2523 s` |
| FP-Growth Mining Duration (Median) | `14.2498 s` (`15.3264 s` total) | `25.1933 s` (`26.4495 s` total) |
| ECLAT Mining Duration (Median) | `1.9404 s` (`3.0164 s` total) | `3.2728 s` (`4.5280 s` total) |
| **ECLAT Speedup (Mining / Total)** | **`7.34×`** / `5.08×` | **`7.70×`** / `5.84×` |
| Peak Memory (`FP-Growth` vs `ECLAT`) | `74,295.02 KB` vs `427.89 KB` | `103,267.75 KB` vs `613.74 KB` |

Notice how ECLAT's vertical TID-Set bit/set intersection eliminates recursive FP-Tree pointer allocations (~`168×` smaller peak memory at `0.015`, `613.7 KB` vs `103.3 MB`), scaling sharply on sparse `31,612 × 4,723` real-world retail matrices!

## 3. Threshold Sensitivity Trade-Off (`threshold_analysis.json`)
- `min_support = 0.05`: `30` singletons, `0` rules (`0.0%` coverage).
- `min_support = 0.03`: `120` itemsets, `18` rules at `0.20` conf (`41.42%` train tx coverage, `14` SKUs).
- `min_support = 0.02`: `335` itemsets, `123` rules at `0.20` conf (`60.28%` train tx coverage, `43` SKUs); at `0.30` conf (`103` rules), at `0.50` conf (`33` rules).
- `min_support = 0.015`: `587` itemsets, `306` rules at `0.20` conf (`72.47%` train tx coverage, `83` SKUs); at `0.30` conf (`249` rules), at `0.50` conf (`100` rules).

## 4. Top Real-World Rules Discovered (`min_support = 0.015`)
- `{PINK REGENCY TEACUP AND SAUCER, ROSES REGENCY TEACUP AND SAUCER} -> {GREEN REGENCY TEACUP AND SAUCER}`: Support `0.0170` (`537/31,612`), Confidence **`0.9164`**, Lift **`28.21`**, Conviction `11.57`.
- `{GREEN REGENCY TEACUP AND SAUCER, PINK REGENCY TEACUP AND SAUCER} -> {ROSES REGENCY TEACUP AND SAUCER}`: Confidence **`0.8606`**, Lift **`25.45`**, Conviction `6.93`.
