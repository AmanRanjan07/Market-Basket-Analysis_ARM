# External Validation Limitations & Scope Boundaries (Phase 9.1)

1. **Absence of Genuine Wholesale / Cost Margin Data in UCI Online Retail II:**
   - Although UCI includes real selling prices (`Price` in `GBP`), it provides zero unit wholesale cost (`cost_price`) records. Consequently, **Profitability (`P`) could NOT be externally validated on real data** (`P = UNAVAILABLE`, renormalized cleanly). Commercial profitability lift remains proven only under seeded proxy margins on Dataset C.
2. **Absence of Native Product Category Hierarchy in UCI:**
   - Without category slugs in `online_retail_II.xlsx`, Customer Relevance (`R`) fell back strictly to product-level purchase affinity rather than category affinity (`Uncategorized`), limiting relevance generalization for sparse SKUs.
3. **Domain Difference (UK Non-Store Gift & B2B Wholesale vs Indian Consumer Supermarket):**
   - UCI reflects predominantly weekday daylight UK giftware/wholesale ordering (`87.69%` weekday, `94.13%` morning/afternoon, mean `25.10` items/invoice, max spend `£451,867.97`), structurally distinct from daily Indian consumer grocery baskets (`mean = 5.04`, evening peak).
4. **Missing Customer IDs (`2,922` Clean Invoices / `225,955` Clean Lines):**
   - Unidentified UK guest checkouts could be included in association mining and guest evaluation (`R = UNAVAILABLE`), but could not enrich customer-cluster tracking or RFM segmentation (`5,852` ID'd users total; `5,183` train).
5. **Single-Item Leave-One-Out Offline Proxy vs Online A/B Testing:**
   - Held-out offline evaluation (`n = 7,366` masks 1 item per multi-item invoice) measures offline basket reconstruction, not causal online click-through or cart add-on conversion in production.
6. **Enhanced BVS Accuracy Trade-off Exposed Openly:**
   - Re-ranking without cost/category anchors under B2B wholesale repeat habits decreased raw `HR@5` slightly (`0.0611 vs 0.0634`, `p = 0.0410`), establishing clear scientific boundaries on when multi-objective re-ranking vs `Association + Stability` should be deployed.
