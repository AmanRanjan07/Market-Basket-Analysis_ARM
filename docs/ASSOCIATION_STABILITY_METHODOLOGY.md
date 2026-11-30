# Temporal Association Stability (`S`) Methodology

Implemented in [stability.py](file:///c:/Users/91799/Desktop/mba1/ai-service/enhanced_mba/stability.py).

## 1. Chronological Equal-Volume Windows
Rather than partitioning sparse dates unevenly, timestamped training orders are sorted chronologically (`(_ts_utc, canonical_transaction_id)`) and partitioned into $W = 4$ non-overlapping equal-volume windows (`1,905` transactions per window across `7,620` training orders in `basketiq_synthetic`).

For datasets lacking calendar timestamps (`legacy_instacart`), stability is **never fabricated** from order sequence numbers and explicitly returns `available = False, reason = "UNAVAILABLE_NO_CALENDAR_TIMESTAMPS"`.

## 2. Per-Window Evidence & Anti-Fluke Guard
A window $w$ contributes sufficient evidence for rule $X \to b$ iff:
- $\text{count}_w(X) \ge 5$ (`min_window_ant_count = 5`) and $\text{count}_w(X \cup \{b\}) \ge 1$.
- Windows below antecedent threshold are **not** penalized as zero-confidence failures; instead they reduce $\text{coverage} = \dfrac{W_{\text{supp}}}{W}$.
- **Minimum Supported Windows Guard:** Rules with $W_{\text{supp}} < 2$ (`min_supported_windows = 2`) return `available = False` so a single-window fluke never achieves `S = 1.0`.

## 3. Stability Score Formula
Across supported windows $w_1, \dots, w_m$ ($m \ge 2$):
$$\text{CV}_{\text{conf}} = \frac{\sigma(\text{conf}_w)}{\max(\mu(\text{conf}_w), 10^{-6})}, \qquad \text{confidence\_consistency} = \frac{1}{1 + \text{CV}_{\text{conf}}}$$
$$\text{positive\_persistence} = \frac{1}{m}\sum_{j=1}^{m}\mathbb{I}[\text{lift}_{w_j} > 1.0]$$
$$S(X \to b) = \text{clip}_{[0,1]}\!\Big(\frac{m}{W}\big(0.50\cdot\text{confidence\_consistency} + 0.50\cdot\text{positive\_persistence}\big)\Big)$$

## 4. Observed Training Results
- **`basketiq_synthetic`:** `164 / 164` FP-Growth rules achieved valid stability (`W = 4`, `[1905, 1905, 1905, 1905]` transactions).
- **`legacy_instacart`:** `0 / 1238` rules scored (`UNAVAILABLE_NO_CALENDAR_TIMESTAMPS`).
- **Predictive Value:** In sub-validation ablation (`0.005`), adding stability (`A_plus_S`) improved `HR@5` (`0.274564 -> 0.278049`) and `NDCG@5` (`0.163921 -> 0.166943`), confirming stable patterns generalize better out-of-time.
