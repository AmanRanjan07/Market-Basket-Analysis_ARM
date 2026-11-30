# BasketIQ — Faithful Association Network Graph Design

**Files:** [service.py](../ai-service/research_eval/service.py) (`get_association_network`), [AssociationMiningTab.jsx](../frontend/src/components/analytics/AssociationMiningTab.jsx)

## Hyperedge Integrity vs Pairwise Distortion
Traditional co-occurrence viewers often flatten `{A, B} -> C` into two separate arrows (`A -> C`, `B -> C`), falsely implying either item alone implies `C`.

BasketIQ prevents this distortion:
1. **1-to-1 Rules (`|A| = 1, |C| = 1`):** Rendered as directed `Product Node -> Product Node` SVG edges weighted by confidence and styled with category-distinct fills.
2. **Multi-Item Antecedent Rules (`|A| > 1`):** Routed explicitly through a distinct diamond **`rule_conjunction`** hyperedge node (`kind: "rule_conjunction"`), joining each antecedent member (`dash-edge`) into the conjunction diamond before exiting to the consequent (`solid arrow`).
3. **Interactive Controls:** Users can tune minimum confidence, minimum lift, zoom (`0.7×–1.6×`), reset layout, click nodes to dim unrelated edges, and see explicit truncation accounting (`displayedRuleCount` of `totalFilteredRules`, capped at 32–60 edges to avoid SVG hairball clutter).
