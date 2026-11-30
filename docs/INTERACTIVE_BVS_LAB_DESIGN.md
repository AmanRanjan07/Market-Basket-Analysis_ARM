# BasketIQ — Interactive BVS Simulation Laboratory Design

**Files:** [BvsLaboratoryTab.jsx](../frontend/src/components/analytics/BvsLaboratoryTab.jsx), [AdminAnalyticsController.java](../backend/src/main/java/com/smartgrocery/admin/AdminAnalyticsController.java) (`/bvs-lab/simulate`), [main.py](../ai-service/main.py) (`/analytics/bvs-lab/simulate`)

## Key Capabilities & Scientific Safeguards
1. **6-Signal Slider Steering:** Interactive sliders for Association ($w_A$), Customer Relevance ($w_R$), Simulated Gross Margin ($w_P$), Temporal Stability ($w_S$), Novelty ($w_N$), and Period Context ($w_T$) normalize proportionally ($\sum w_i = 1.000$) in real time before calling the backend simulation endpoint.
2. **Side-by-Side Traditional vs Enhanced Rank-Shift Inspection:** Displays Traditional FP-Growth Top-K next to Enhanced BVS Top-K with exact delta badges (`+2`, `-1`, `0`), Evidence Coverage %, and click-to-inspect `RadarPolygon` + `ContributionWaterfall`.
3. **Experimental Sandbox Isolation:** Runs exclusively on pre-trained Phase 4/5/6 artifacts in memory; verified by pytest (`test_bvs_simulator_runs_live_without_mutating_frozen_results`) to leave `final_evaluation_results.json` byte-for-byte unchanged.
4. **Honest Metric Labeling:** Displays explicit UI notice clarifying that Composite BVS (`0–100`) is a weighted priority index, **not** a purchase probability.
