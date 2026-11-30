"""
Traditional Market Basket Analysis Recommendation Service & Explainability Formatter.
Strict Phase 4 scope: ranks candidates strictly by traditional rule metrics
(confidence desc -> lift desc -> support desc -> rule_id asc) without BVS/segmentation/temporal factors.
"""

import json
from pathlib import Path
from typing import Any, Dict, Iterable, List, Optional, Tuple

from .artifacts import ArtifactValidationError, list_available_datasets, load_mining_artifacts
from .config import DEFAULT_ARTIFACT_ROOT, DEFAULT_CATALOGUE_PATH, validate_algorithm_name, validate_dataset_id
from .rule_index import RuleIndex


def format_rule_explanation(rule: Dict[str, Any], metadata: Dict[str, Any]) -> str:
    dataset_id = metadata.get("dataset_id", rule.get("dataset_id", "unknown"))
    is_synth = bool(metadata.get("is_synthetic", rule.get("is_synthetic", True)))
    origin = (
        f"simulated BasketIQ training dataset ({dataset_id})"
        if is_synth
        else f"training dataset ({dataset_id})"
    )
    ant_text = " + ".join(rule.get("antecedent_names") or rule.get("antecedent", []))
    cons_text = " + ".join(rule.get("consequent_names") or rule.get("consequent", []))
    conf_pct = round(float(rule["confidence"]) * 100.0, 1)
    return (
        f"In the {origin}, {conf_pct:.1f}% of baskets containing {ant_text} "
        f"also contained {cons_text} "
        f"(Lift {float(rule['lift']):.2f}, Support {float(rule['support']):.4f}, "
        f"{int(rule['combined_support_count'])}/{int(rule['total_transactions'])} training orders)."
    )


class TraditionalMBAService:
    """Thread-safe lazy loader & traditional MBA rule recommendation baseline."""

    def __init__(
        self,
        artifact_root: Optional[Path] = None,
        catalogue_path: Optional[Path] = DEFAULT_CATALOGUE_PATH,
    ):
        self.artifact_root = artifact_root or DEFAULT_ARTIFACT_ROOT
        self.catalogue_path = catalogue_path
        self._cache: Dict[Tuple[str, str], RuleIndex] = {}
        self._sku_by_id: Dict[str, Dict[str, Any]] = {}
        self._load_catalogue()

    def _load_catalogue(self) -> None:
        if self.catalogue_path and Path(self.catalogue_path).exists():
            raw = json.loads(Path(self.catalogue_path).read_text(encoding="utf-8"))
            self._sku_by_id = {p["sku"]: p for p in raw.get("products", []) if p.get("sku")}

    def clear_cache(self) -> None:
        self._cache.clear()

    def get_index(self, dataset_id: str = "basketiq_synthetic", algorithm: str = "fp_growth") -> RuleIndex:
        ds = validate_dataset_id(dataset_id)
        algo = validate_algorithm_name(algorithm)
        key = (ds, algo)
        if key not in self._cache:
            metadata, itemsets, rules = load_mining_artifacts(ds, algo, artifact_root=self.artifact_root)
            self._cache[key] = RuleIndex(metadata, itemsets, rules)
        return self._cache[key]

    def resolve_canonical_ids(self, dataset_id: str, identifiers: Iterable[str]) -> List[str]:
        """Resolve SKUs (e.g. 'BIQ-001') or canonical IDs ('basketiq:BIQ-001') without numeric guesswork."""
        resolved: List[str] = []
        seen = set()
        for raw in identifiers:
            if not raw or not isinstance(raw, str):
                continue
            token = raw.strip()
            if not token:
                continue
            if ":" in token:
                cid = token
            elif dataset_id == "basketiq_synthetic" and token in self._sku_by_id:
                cid = f"basketiq:{token}"
            elif dataset_id == "legacy_instacart":
                cid = f"legacy_instacart:{token}"
            else:
                cid = token
            if cid not in seen:
                seen.add(cid)
                resolved.append(cid)
        return resolved

    def _extract_sku(self, canonical_product_id: str) -> Optional[str]:
        if canonical_product_id.startswith("basketiq:"):
            return canonical_product_id.split(":", 1)[1]
        return None

    def recommend(
        self,
        basket_items: List[str],
        dataset_id: str = "basketiq_synthetic",
        algorithm: str = "fp_growth",
        limit: int = 4,
        active_skus: Optional[set] = None,
    ) -> Dict[str, Any]:
        """
        Traditional Market Basket recommendation baseline:
          1. Resolve canonical IDs cleanly.
          2. Match rules with A subset of basket and B disjoint from basket.
          3. Filter out items already in basket and unavailable/unmappable catalogue items when active_skus provided.
          4. Deduplicate consequent candidates by best supporting rule (confidence desc -> lift desc -> support desc).
          5. Return rule-traceable explanations & provenance.
        """
        index = self.get_index(dataset_id, algorithm)
        meta = index.metadata
        canonical_basket = self.resolve_canonical_ids(dataset_id, basket_items)
        basket_set = set(canonical_basket)
        matched_rules = index.match_basket(canonical_basket)

        # Deduplicate recommended product IDs while retaining best supporting rule + supporting count
        best_by_candidate: Dict[str, Dict[str, Any]] = {}
        support_rule_counts: Dict[str, int] = {}

        for r in matched_rules:
            for cons_cid, cons_name in zip(r["consequent"], r.get("consequent_names", r["consequent"])):
                if cons_cid in basket_set:
                    continue
                sku = self._extract_sku(cons_cid)
                if active_skus is not None:
                    if not sku or sku not in active_skus:
                        continue
                elif dataset_id == "basketiq_synthetic" and self._sku_by_id:
                    if not sku or sku not in self._sku_by_id:
                        continue

                support_rule_counts[cons_cid] = support_rule_counts.get(cons_cid, 0) + 1
                prev = best_by_candidate.get(cons_cid)
                if prev is None:
                    best_by_candidate[cons_cid] = {"rule": r, "name": cons_name, "sku": sku}
                else:
                    pr = prev["rule"]
                    cur_key = (float(r["confidence"]), float(r["lift"]), float(r["support"]))
                    prev_key = (float(pr["confidence"]), float(pr["lift"]), float(pr["support"]))
                    if cur_key > prev_key or (cur_key == prev_key and r["rule_id"] < pr["rule_id"]):
                        best_by_candidate[cons_cid] = {"rule": r, "name": cons_name, "sku": sku}

        ranked = sorted(
            best_by_candidate.items(),
            key=lambda kv: (
                -float(kv[1]["rule"]["confidence"]),
                -float(kv[1]["rule"]["lift"]),
                -float(kv[1]["rule"]["support"]),
                kv[1]["rule"]["rule_id"],
            ),
        )[:limit]

        recommendations: List[Dict[str, Any]] = []
        for cons_cid, entry in ranked:
            r = entry["rule"]
            recommendations.append({
                "canonicalProductId": cons_cid,
                "sku": entry["sku"],
                "productName": entry["name"],
                "ruleId": r["rule_id"],
                "algorithm": algorithm,
                "datasetId": dataset_id,
                "isSynthetic": bool(meta.get("is_synthetic", True)),
                "isAssociationRule": True,
                "metricsAvailable": True,
                "antecedents": r["antecedent"],
                "antecedentNames": r.get("antecedent_names", r["antecedent"]),
                "consequents": r["consequent"],
                "consequentNames": r.get("consequent_names", r["consequent"]),
                "support": round(float(r["support"]), 6),
                "confidence": round(float(r["confidence"]), 6),
                "lift": round(float(r["lift"]), 6),
                "leverage": round(float(r["leverage"]), 6),
                "conviction": round(float(r["conviction"]), 6) if r.get("conviction") is not None else None,
                "convictionIsInfinite": bool(r.get("conviction_is_infinite", False)),
                "combinedSupportCount": int(r["combined_support_count"]),
                "totalTrainingTransactions": int(r["total_transactions"]),
                "supportingRuleCount": support_rule_counts.get(cons_cid, 1),
                "score": round(float(r["confidence"]), 6),
                "rankingPolicy": "confidence_desc_then_lift_desc_then_support_desc",
                "reason": format_rule_explanation(r, meta),
            })

        return {
            "datasetId": dataset_id,
            "algorithm": algorithm,
            "isSynthetic": bool(meta.get("is_synthetic", True)),
            "provenance": meta.get("provenance", {}),
            "totalTrainingTransactions": meta.get("total_training_transactions", 0),
            "matchedRuleCount": len(matched_rules),
            "recommendations": recommendations,
        }

    def available_models(self) -> List[Dict[str, Any]]:
        return list_available_datasets(artifact_root=self.artifact_root)


mba_service = TraditionalMBAService()
