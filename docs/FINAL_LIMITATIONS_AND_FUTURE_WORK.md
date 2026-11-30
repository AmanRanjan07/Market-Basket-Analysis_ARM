# BasketIQ — Final Limitations and Future Work

## 1. Current Verified Limitations

1. **Synthetic Wholesale Margins on Dataset C:** BasketIQ Synthetic (`9,525` orders, `180` SKUs) uses curated retail prices and synthetic demo cost prices; real commercial gross-profit uplift requires genuine ERP wholesale cost feeds.
2. **External Benchmark Generalization (UCI Online Retail II):** Without category taxonomy or wholesale cost prices (`Profitability = UNAVAILABLE`), renormalized Balanced BVS (`HR@5 = 0.0611`) trails Traditional FP-Growth (`0.0634`, `p = 0.041`) on B2B wholesale repeat orders, though both outperform Popularity (`0.0228`) by ~2.7×.
3. **Statistical Significance on Held-Out Accuracy:** On Dataset C (`B = 2,000` cluster bootstrap), Enhanced Balanced improves `HR@5` (`+5.34%`, `p = 0.0570`) without crossing `p < 0.05` individually, whereas `Association + Stability` (`+8.70%`, `p = 0.0005`), Simulated Margin (`+1.46 pp`, `p = 0.0005`), and Novelty (`+3.15%`, `p = 0.0005`) are statistically significant.
4. **Local H2 Persistence:** When running with the local H2 profile, in-memory `demo_transactions` reset on server restart unless the owner configures isolated MySQL (`basketiq_dev`).
5. **Association vs Causality:** Mined rules, lift, and BVS reflect historical co-occurrence evidence in observed transactions, not causal purchase predictions.

## 2. Future Work

- Integrate live ERP wholesale cost & supplier feeds into `operational_lifecycle.py` for real margin optimization.
- Connect the isolated `basketiq_dev` MySQL instance for persistent multi-session demonstration storage.
- Benchmark sequential/transformer next-basket models alongside interpretable 6-Signal BVS.
- Conduct controlled online A/B merchandising trials in a pilot retail deployment.
