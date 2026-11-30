# BasketIQ — Temporal Purchase Analytics Methodology (`temporal.py`)

**Module:** `ai-service/intelligence/temporal.py`  
**Timezone Policy:** `Asia/Kolkata` (`UTC+05:30`); relative-only datasets (`legacy_instacart`) retain `has_calendar_dates = false` and never fabricate dates or seasons.

---

## 1. Inclusive Engineering Boundaries

| Period Key | Inclusive Hour Range (`IST`) | `basketiq_synthetic` Orders (`N=7,620`) | Share |
| --- | --- | ---: | ---: |
| `EARLY_MORNING` | `00:00 – 05:59` (`0..5`) | `0` | `0.00%` |
| `MORNING` | `06:00 – 11:59` (`6..11`) | `1,945` | `25.52%` |
| `AFTERNOON` | `12:00 – 16:59` (`12..16`) | `2,464` | `32.34%` |
| `EVENING` | `17:00 – 20:59` (`17..20`) | `2,757` | `36.18%` |
| `NIGHT` | `21:00 – 23:59` (`21..23`) | `454` | `5.96%` |

- **Weekday vs. Weekend:** Weekdays (`Mon–Fri`): `4,847` (`63.61%`), Weekends (`Sat–Sun`): `2,773` (`36.39%`; Saturday `18.45%`, Sunday `17.94%`).
- **Monthly & Meteorological Seasons (Synthetic Training Span `2025-11` to `2026-08`):** Average basket size remains flat (`4.87` to `5.36`) and AOV stays near `₹696–₹751` across months. Post-Monsoon shows only `9.08%` share solely because September–October 2026 lie mostly beyond the August 22 cutoff (zero Diwali/festival spikes were encoded or fabricated).

---

## 2. Temporal Product Affinity Formula (`validate_temporal_fixture`)

For product $P$ in temporal context $T$ (with $N(T) \ge 20$ and $\text{count}(P \in T) \ge 3$):
$$\text{affinity\_ratio}(P, T) = \frac{\text{count}(P \in T) / N(T)}{\text{count}(P) / N}$$
- **Hand-Calculated Fixture Passed:** $N=100$, Global Tea `20` (`0.20`), Morning (`40` orders) Tea `12` (`0.30`) $\implies$ ratio **`1.50`**.
- **Top Observed Synthetic Ratios:** Night Chips/Popcorn (`4.30x` / `4.20x` lift above global), Morning Brown Eggs (`3.67x`), Morning Table Butter (`3.56x`), Morning Peanut Butter (`3.49x`).
