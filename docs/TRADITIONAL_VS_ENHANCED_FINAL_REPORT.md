# BasketIQ — Traditional MBA vs Enhanced MBA (BVS) Final Research Report

## 1. Strict Separation: Tuning Validation vs Final Held-Out Test
BasketIQ strictly preserves two separate empirical checkpoints so hyperparameter choice never snoops on test labels:
1. **Phase 6 Internal Validation (`6,096` sub-train / `1,524` sub-val orders; `1,435` eligible):** Used exclusively for sanity checking score normalization, cold-start fallbacks, and component behavior prior to Phase 9 (`traditional_0.005`: `HR@5 = 0.2746`, `Margin = 25.00%`; `enhanced_balanced_0.005`: `HR@5 = 0.2599`, `Margin = 26.82%`).
2. **Phase 9 Single-Shot Frozen Held-Out Test (`7,620` train / `1,905` test orders; `1,761` eligible):** Executed once after freezing SHA-256 protocol `4e3fb4b24d4f5c10...`.

## 2. Head-to-Head Findings (`min_support = 0.005`, Dataset C)
- **Top-5 Hit Rate (`HR@5`):** `enhanced_balanced_0.005` reaches **`0.3027`** vs `traditional_0.005` **`0.2873`** (`+5.34%`, 95% cluster CI `[0.0000, 0.0303]`, `p = 0.0570` -> *statistically borderline / non-significant at α=0.05*).
- **Ranking Quality (`NDCG@5` & `MRR`):** `0.1848` vs `0.1763` (`+4.80%`, `p = 0.1464` -> *NS*), `MRR 0.1593` vs `0.1557`.
- **Top-K Rank-Shift Fidelity:** Traditional and Enhanced operate on identical rule-derived candidates (`94.72%` availability), yet re-ranking reshuffles ordering cleanly without inventing unsupported items.
- **Simulated Gross Margin Proxy:** Covered Top-5 Est. Gross Margin increases from `25.32%` to **`26.78%`** (`+1.4622 pp`, 95% CI `[1.3596, 1.5660]`, `p = 0.0005`, *statistically significant* under synthetic wholesale cost proxies).
- **Discovery Novelty:** Mean Top-5 Novelty increases from `0.5278` to **`0.5444`** (`+3.15%`, `p = 0.0005`, *statistically significant*).
- **Highest Accuracy Single Variant:** `association_plus_stability_0.005` (`HR@5 = 0.3123`, `+8.70%` over `traditional_0.005`, `p = 0.0005`).

## 3. Conclusion
Traditional MBA excels on pure staple confidence in hyper-compact catalogues (`legacy_instacart`, `n=75`), whereas **Enhanced MBA (BVS)** achieves superior balanced accuracy–margin–novelty trade-offs across realistic Indian supermarket assortments (`180` SKUs, `min_support = 0.005`), forming an efficient Pareto frontier tunable to retail objectives without violating rule provenance.
