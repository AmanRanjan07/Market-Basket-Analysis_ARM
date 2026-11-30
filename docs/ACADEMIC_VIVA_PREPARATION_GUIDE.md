# BasketIQ — Academic Faculty Viva Preparation Guide (DSCI-07)

Concise, defensible faculty Q&A notes grounded in observed code and empirical artifacts:

1. **Q: Why is `enhanced_balanced_0.005` HR@5 p-value = `0.0570` instead of `< 0.05`? Does Enhanced MBA fail?**
   - **A:** No. Our evaluation respects customer-level clustering (`697` unique customers across `1,761` baskets, B=2,000) rather than inflating significance via naive order-level independence assumptions. Balanced BVS deliberately weights multiple objectives (profit proxy `0.15`, novelty `0.10`), achieving borderline accuracy gain (`+5.34%`) alongside statistically significant margin-proxy (`+1.46 pp`, `p=0.0005`) and novelty (`+3.15%`, `p=0.0005`) improvements. When focusing strictly on rule stability (`association_plus_stability_0.005`), HR@5 rises `+8.70%` (`0.3123`, `p=0.0005`).

2. **Q: Why is K-Means Silhouette only `0.3235`?**
   - **A:** In supermarket shopping, customer spend and order frequency vary along continuous trajectories rather than separated islands. Reporting Silhouette `< 0.40` honestly acknowledges this natural overlap, which is why BasketIQ pairs `k=2` unsupervised centroids with interpretable 7-tier RFM rules rather than forcing artificial `k=7` K-Means overfitting (`cluster sizes drop to 16`).

3. **Q: Is the Composite Business Value Score (BVS) a calibrated purchase probability?**
   - **A:** Explicitly **no**. BVS is a convex-weighted multi-criteria priority score normalized onto `[0, 1]` (`0–100` UI index) combining rule strength, customer relevance, margin proxy, temporal stability, novelty, and context — with proportional weight renormalization when optional signals (e.g., cold-start `R` or legacy `P`) are unavailable.

4. **Q: How did you guarantee multi-item rules aren't misrepresented in the Network Graph?**
   - **A:** Every rule `{A, B} -> C` routes antecedents through an explicit diamond `rule_conjunction` hyperedge node before reaching `C`, never flattening multi-item premises into misleading pairwise links.

5. **Q: Are your profitability numbers real store profits?**
   - **A:** No. Dataset C wholesale prices use explicit `SYNTHETIC_DEMO` cost provenance, Legacy Dataset A sets profitability cleanly to `UNAVAILABLE`, and genuine UCI Dataset B (`GBP`) also marks Profitability strictly `UNAVAILABLE` because the UCI workbook has no wholesale cost prices. Moreover, public customer recommendation APIs strictly strip all wholesale costs and margins.

6. **Q: Why did Enhanced Balanced BVS score slightly LOWER than Traditional FP-Growth on genuine UCI Online Retail II (`0.0611` vs `0.0634`, `p = 0.041`)?**
   - **A:** That is our most valuable external-validation insight. First, UCI lacks both category labels (`Uncategorized`) and wholesale unit costs (`P = UNAVAILABLE`), removing two primary pillars of Balanced BVS. Second, UCI buyers are predominantly B2B UK gift wholesalers (`mean = 25.10` items/invoice) placing dense repeat reorders where pure rule confidence/lift and stability (`association_plus_stability_0.015 = 0.0624`, `p = 0.3813` NS) dominate; nudging re-ranking toward unfamiliar items (`Novelty`) slightly hurts repeat hit rate — whereas on categorized consumer retail (`Dataset C`), `Balanced BVS` balances hit accuracy (`0.3027 vs 0.2873`) with `+1.46 pp` margin proxy & `+3.15%` novelty, and **genuine MBA beats naive Popularity `2.78×` on UCI (`0.0634` vs `0.0228`)**.

7. **Q: How did you parse the `45.6 MB` UCI Excel workbook cleanly without extra libraries or data leakage?**
   - **A:** We wrote a zero-dependency O(1)-memory OOXML streaming reader (`ai-service/external_eval/xlsx_reader.py`) using Python's stdlib `zipfile` + `xml.etree.ElementTree`, reconciled all `1,067,371` raw lines down to `39,516` clean invoices (`0` discrepancy), kept guest invoices out of RFM/clustering (`5,183` ID'd training customers), verified `0` chronological `Train ∩ Test` overlap (`2011-08-19 11:46` cutoff), and froze SHA-256 protocol `5d7161c3aa3d...` before reading any held-out target.
