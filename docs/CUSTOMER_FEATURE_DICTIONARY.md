# BasketIQ — Customer Feature Mathematical Dictionary (Phase 5)

**Implementations:** `ai-service/intelligence/{customer_profiles.py, rfm.py, affinity.py, temporal.py}`

| Feature | Exact Mathematical / Procedural Definition | Valid Domain / Range | Missing / Unavailable Policy |
| --- | --- | --- | --- |
| `total_orders` ($F$) | Count of distinct eligible `canonical_transaction_id` values in training split | Integer $\ge 1$ (or `0` cold-start) | `0` (`NO_HISTORY`) |
| `total_units` | $\sum \text{quantity}$ across eligible customer line items | Float $> 0$ | `0` |
| `avg_basket_size` | Mean distinct items per eligible order | Float $\ge 1.0$ | `None` |
| `total_spend` ($M$) | $\sum (\text{quantity} \times \text{unit\_price})$ over eligible orders | Non-negative `INR` | `None` if prices unavailable |
| `avg_order_value` | $M / F$ | Non-negative `INR` | `None` if monetary unavailable |
| `recency_days` ($R$) | $(\text{cutoff\_timestamp} - \text{last\_order\_timestamp}) / 86400$ | Float $\ge 0.0$ days | `None` if no calendar dates |
| `purchase_consistency` | $1 / (1 + \sigma_{\Delta t} / \mu_{\Delta t})$ over chronological inter-order gaps | `(0, 1]` | `None` if $< 2$ intervals or no timestamps |
| `unique_product_ratio` | Distinct products purchased / total item line occurrences | `(0, 1]` | `0.0` |
| `repeat_purchase_ratio` | Fraction of distinct purchased products ordered in $\ge 2$ distinct orders | `[0, 1]` | `0.0` |
| `category_diversity_entropy` | Normalized Shannon entropy $-\frac{1}{\ln K}\sum_{c=1}^{K} p_c \ln p_c$ ($K$ categories hit) | `[0, 1]` (`0` if $K \le 1$) | `0.0` |
| `category_concentration_hhi` | Herfindahl index $\sum p_c^2$ over distinct-order category share | `(0, 1]` | `0.0` |
| `decayed_frequency` (Product Affinity) | $\frac{\text{orders}(u, i)}{\text{orders}(u)} \cdot \exp(-\frac{\ln 2}{60} \cdot \text{age\_days})$ | `(0, 1]` | Neutral decay `1.0` if no calendar dates |
| `cat_basket_penetration` | $\text{distinct orders of } u \text{ containing category } c / \text{orders}(u)$ | `[0, 1]` | `0.0` |
