# Estimated Profitability (`P`) Scoring Methodology

Implemented in [profitability.py](file:///c:/Users/91799/Desktop/mba1/ai-service/enhanced_mba/profitability.py).

## 1. Exact Gross Margin Definitions & Cost Provenance
- **Estimated Unit Gross Profit:** $\pi_{\text{unit}}(b) = \text{price}(b) - \text{costPrice}(b)$.
- **Estimated Gross Margin Ratio:** $m(b) = \dfrac{\pi_{\text{unit}}(b)}{\text{price}(b)}$ (valid iff $\text{price} > 0$ and $\text{costPrice} \neq \text{None}$, rejecting negative costs with `ValueError`).
- **Provenance Tracking:** Every record retains `costPriceSource` (`SYNTHETIC_DEMO` on seeded BasketIQ items, `ACTUAL` for admin-entered wholesale costs, or `UNAVAILABLE` on legacy/costless SKUs). Missing cost returns `available = False, score = None`.

## 2. High-Ticket Sacks Anti-Dominance Normalization
If raw ₹ rupee unit profit were min-max normalized linearly, expensive 5 kg bulk sacks (`₹699`) would always score `~1.0` while everyday high-margin condiments (`30%+` margin) would collapse near `0.0`. Therefore:
1. Unit gross profit uses $\ln(1 + \max(0, \pi_{\text{unit}}))$ capped at the **95th percentile** (`unit_profit_log_p95`: bounds `[1.5041, 4.0952]` across `180` SKUs).
2. Margin ratio is min-max normalized (`margin_ratio_minmax`: bounds `[0.1368, 0.3600]` across `180` SKUs).
3. Combined cleanly:
   $$P(b) = 0.50 \cdot \text{norm}_{\log,\text{p95}}(\pi_{\text{unit}}) + 0.50 \cdot \text{norm}(m(b)) \in [0, 1]$$

## 3. Strict Public Privacy Isolation
Wholesale `costPrice`, `costPriceSource`, `estimatedUnitGrossProfit`, `estimatedGrossMarginPct`, and `profitabilityDetails` are **strictly stripped** from all public/customer recommendation endpoints (`/api/recommendations/*`, `ProductDto` via `@JsonInclude(NON_NULL)`, and `/enhanced-mba/recommend` when `includeAdminBreakdown=False`) and visible only to `ROLE_ADMIN`.
