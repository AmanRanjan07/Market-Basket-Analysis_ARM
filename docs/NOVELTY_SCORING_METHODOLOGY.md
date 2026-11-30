# Discovery Novelty (`N`) Scoring Methodology

Implemented in [novelty.py](file:///c:/Users/91799/Desktop/mba1/ai-service/enhanced_mba/novelty.py).

## 1. Smoothed Global Self-Information
From training transactions only ($N_{\text{train}}$ baskets, vocabulary size $|V|$, Laplace $\alpha = 1.0$):
$$p_{\text{smooth}}(b) = \frac{\text{orders\_with}_b + \alpha}{N_{\text{train}} + \alpha \cdot |V|}$$
$$I(b) = -\log_2 p_{\text{smooth}}(b) \text{ (bits)}$$

**Fixture Verification (`section_30_novelty_exact`):** $p = 0.25 \implies I = 2.0\text{ bits}$; $p = 0.0625 \implies I = 4.0\text{ bits}$.

**Zero-Support / Rare Item Guard:** Only items with $\text{training\_order\_count} \ge 5$ (`novelty_min_global_support_count = 5`) enter min-max normalization; unobserved or ultra-rare catalogue items receive `available = False` instead of artificially scoring maximum novelty `1.0`. On `basketiq_synthetic`, `180 / 180` SKUs met reliability evidence (`min = 5`).

## 2. Personal Unfamiliarity Blend
- **Known Customer (`LIMITED_HISTORY` / `ESTABLISHED_HISTORY`):**
  $$u(u, b) = 1 - \text{customer\_order\_frequency}(u, b)$$
  $$N(u, b) = \text{clip}_{[0, 1]}\!\big(0.60 \cdot \text{global\_novelty\_norm}(b) + 0.40 \cdot u(u, b)\big)$$
- **Cold-Start Guest (`NO_HISTORY`):** Uses `global_novelty_norm(b)` cleanly without fabricating personal purchase history.
