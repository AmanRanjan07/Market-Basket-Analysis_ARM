# Association Strength (`A`) Scoring Methodology

Implemented in [association_strength.py](file:///c:/Users/91799/Desktop/mba1/ai-service/enhanced_mba/association_strength.py).

## 1. Sub-Metrics and Training-Only Bounds
For a verified rule $X \to b$:
1. **Log-Normalized Support ($A_{\text{supp}}$):**
   $$\tilde{s} = \ln(1 + \text{support}(X \to b))$$
   Min-max normalized across all eligible rules in the training rule artifact.
   In `basketiq_synthetic` (`164` rules), $\text{support} \in [0.010054, 0.026164]$.
2. **Bounded Confidence ($A_{\text{conf}}$):**
   $$A_{\text{conf}} = \text{clip}_{[0, 1]}(\text{confidence}(X \to b))$$
3. **Capped Positive Lift Excess ($A_{\text{lift}}$):**
   Rules with $\text{lift} \le 1.0$ contribute zero lift elevation ($0.0$). Positive lift excess is compressed smoothly via log-scaling and capped at the 95th percentile of $\ln(1 + \max(0, \text{lift} - 1))$ across the training rules (`lift_excess_p95_cap = 4.664112` on synthetic rules) so rare low-denominator spikes cannot dominate `A`.

## 2. Convex Sub-Aggregation
Using default sub-weights $(\alpha, \beta, \gamma) = (0.20, 0.40, 0.40)$ configured in `EnhancedMBAConfig`:
$$A(X \to b) = 0.20 \cdot A_{\text{supp}} + 0.40 \cdot A_{\text{conf}} + 0.40 \cdot A_{\text{lift}} \in [0, 1]$$
