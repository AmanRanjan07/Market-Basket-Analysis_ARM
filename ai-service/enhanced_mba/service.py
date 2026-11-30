"""
Cached Runtime Service for Phase 6 Enhanced Market Basket Analysis & BVS Engine.
Reads ONLY safe versioned JSON/CSV artifacts (zero pickle, zero test leakage,
strict cost/profitability separation between public and admin endpoints).
"""

import json
import time
from pathlib import Path
from typing import Any, Dict, List, Optional, Set
import numpy as np
import pandas as pd

from .artifacts import Phase6ArtifactError, load_phase6_artifact, validate_dataset_id
from .config import (
    BVSWeightProfile,
    DEFAULT_CATALOGUE_PATH,
    DEFAULT_PHASE4_ARTIFACT_ROOT,
    DEFAULT_PHASE5_ARTIFACT_ROOT,
    DEFAULT_PHASE6_ARTIFACT_ROOT,
    EnhancedMBAConfig,
    WEIGHT_PROFILES,
    get_weight_profile,
)
from .ranking import rank_recommendations


class EnhancedMBAService:
    """Thread-safe/cached runtime query facade for Phase 6 Enhanced MBA."""

    def __init__(
        self,
        catalogue_path: Path = DEFAULT_CATALOGUE_PATH,
        phase4_root: Path = DEFAULT_PHASE4_ARTIFACT_ROOT,
        phase5_root: Path = DEFAULT_PHASE5_ARTIFACT_ROOT,
        phase6_root: Path = DEFAULT_PHASE6_ARTIFACT_ROOT,
        operational_manager: Optional[Any] = None,
    ) -> None:
        self.catalogue_path = catalogue_path
        self.phase4_root = phase4_root
        self.phase5_root = phase5_root
        self.phase6_root = phase6_root
        self._cache: Dict[str, Dict[str, Any]] = {}
        self._catalogue_cache: Optional[Dict[str, Any]] = None
        self._operational_manager = operational_manager
        self._op_rules_cache: Dict[str, List[Dict[str, Any]]] = {}

    def _get_operational_manager(self):
        if self._operational_manager is None:
            from operational_lifecycle import OperationalModelManager
            self._operational_manager = OperationalModelManager()
        return self._operational_manager

    def _load_active_operational_rules(self, dataset_id: str):
        if dataset_id != "basketiq_synthetic":
            return None, None, None
        try:
            mgr = self._get_operational_manager()
            status = mgr.get_status()
            active_ver = status.get("activeVersion")
            if not active_ver:
                return None, None, None
            if active_ver not in self._op_rules_cache:
                rules_file = mgr.versions_dir / active_ver / "fp_growth_rules.json"
                if not rules_file.exists():
                    return None, None, None
                doc = json.loads(rules_file.read_text(encoding="utf-8"))
                self._op_rules_cache.clear()
                self._op_rules_cache[active_ver] = doc.get("rules", [])
            meta = status.get("activeMetadata") or {}
            return active_ver, meta.get("sourceProvenance", "LIVE_APPLICATION_ORDERS"), self._op_rules_cache[active_ver]
        except Exception:
            return None, None, None

    def invalidate_cache(self, dataset_id: Optional[str] = None) -> None:
        if dataset_id:
            self._cache.pop(validate_dataset_id(dataset_id), None)
        else:
            self._cache.clear()

    def _load_catalogue(self) -> Dict[str, Any]:
        if self._catalogue_cache is not None:
            return self._catalogue_cache
        by_cid: Dict[str, Dict[str, Any]] = {}
        sku_to_cid: Dict[str, str] = {}
        if self.catalogue_path.exists():
            raw = json.loads(self.catalogue_path.read_text(encoding="utf-8"))
            for p in raw.get("products", []):
                sku = str(p.get("sku") or "")
                if not sku:
                    continue
                cid = f"basketiq:{sku}"
                enriched = {**p, "canonical_product_id": cid}
                by_cid[cid] = enriched
                sku_to_cid[sku.upper()] = cid
        self._catalogue_cache = {"by_cid": by_cid, "sku_to_cid": sku_to_cid}
        return self._catalogue_cache

    def _load_dataset_bundle(self, dataset_id: str) -> Dict[str, Any]:
        ds = validate_dataset_id(dataset_id)
        if ds in self._cache:
            return self._cache[ds]

        t0 = time.perf_counter()
        cat = self._load_catalogue()

        # Phase 4 rules (FP-Growth canonical mining artifact)
        rules_path = self.phase4_root / ds / "fp_growth" / "association_rules.json"
        if not rules_path.exists():
            raise FileNotFoundError(f"Phase 4 FP-Growth rules missing: {rules_path}")
        rules_doc = json.loads(rules_path.read_text(encoding="utf-8"))
        rules = rules_doc.get("rules", [])

        # Phase 5 intelligence artifacts
        p5_dir = self.phase5_root / ds
        prof_doc = json.loads((p5_dir / "customer_profiles.json").read_text(encoding="utf-8"))
        profiles_by_cid = {p["canonical_customer_id"]: p for p in prof_doc.get("profiles", [])}

        rfm_by_cid: Dict[str, Dict[str, Any]] = {}
        rfm_csv = p5_dir / "rfm_features.csv"
        if rfm_csv.exists():
            rfm_df = pd.read_csv(rfm_csv)
            for rec in rfm_df.to_dict(orient="records"):
                rfm_by_cid[str(rec["canonical_customer_id"])] = rec

        cust_prod_doc = json.loads((p5_dir / "customer_product_affinity.json").read_text(encoding="utf-8"))
        cust_cat_doc = json.loads((p5_dir / "customer_category_affinity.json").read_text(encoding="utf-8"))
        seg_doc = json.loads((p5_dir / "segment_product_affinity.json").read_text(encoding="utf-8"))
        seg_rfm_penetration = {
            seg_name: (entry.get("product_penetration") or {})
            for seg_name, entry in seg_doc.get("rfm_segments", {}).items()
        }

        temp_prod_doc = json.loads((p5_dir / "temporal_product_affinity.json").read_text(encoding="utf-8"))
        temp_prod_entries = {
            f"{e['context_type']}:{e['context_value']}::{e['canonical_product_id']}": e
            for e in temp_prod_doc.get("product_affinities", [])
        }

        temp_rule_doc = json.loads((p5_dir / "temporal_rule_contexts.json").read_text(encoding="utf-8"))
        temp_rule_entries = {
            f"{e['context_key']}::{e['rule_id']}": e
            for e in temp_rule_doc.get("rules", [])
        }

        demo_doc = json.loads((p5_dir / "demo_customer_profiles.json").read_text(encoding="utf-8"))

        # Phase 6 artifacts
        norm_doc = load_phase6_artifact(ds, "normalization_parameters.json", self.phase6_root)
        stab_doc = load_phase6_artifact(ds, "rule_stability.json", self.phase6_root)
        nov_doc = load_phase6_artifact(ds, "product_novelty.json", self.phase6_root)
        meta_doc = load_phase6_artifact(ds, "model_metadata.json", self.phase6_root)
        avail_doc = load_phase6_artifact(ds, "component_availability.json", self.phase6_root)
        val_doc = load_phase6_artifact(ds, "validation_results.json", self.phase6_root)
        ablation_doc = load_phase6_artifact(ds, "ablation_results.json", self.phase6_root)
        sens_doc = load_phase6_artifact(ds, "weight_sensitivity_results.json", self.phase6_root)

        load_ms = (time.perf_counter() - t0) * 1000.0
        bundle = {
            "dataset_id": ds,
            "is_synthetic": bool(meta_doc.get("is_synthetic", ds == "basketiq_synthetic")),
            "rules": rules,
            "catalogue_by_cid": cat["by_cid"] if ds == "basketiq_synthetic" else {},
            "sku_to_cid": cat["sku_to_cid"] if ds == "basketiq_synthetic" else {},
            "profiles_by_cid": profiles_by_cid,
            "rfm_by_cid": rfm_by_cid,
            "cust_prod_aff": cust_prod_doc.get("customers", {}),
            "cust_cat_aff": cust_cat_doc.get("customers", {}),
            "seg_rfm_penetration": seg_rfm_penetration,
            "global_popularity": cust_prod_doc.get("global_product_popularity", []),
            "temp_prod_entries": temp_prod_entries,
            "temp_rule_entries": temp_rule_entries,
            "demo_archetypes": demo_doc.get("archetypes", []),
            "norm_params": norm_doc.get("parameters", {}),
            "stability_by_rule": stab_doc.get("by_rule_id", {}),
            "stability_summary": stab_doc.get("summary", {}),
            "novelty_catalog": nov_doc,
            "metadata": meta_doc,
            "component_availability": avail_doc,
            "validation": val_doc,
            "ablation": ablation_doc,
            "sensitivity": sens_doc,
            "cold_load_ms": round(load_ms, 2),
        }
        self._cache[ds] = bundle
        return bundle

    def _resolve_basket_cids(self, basket_items: List[str], bundle: Dict[str, Any]) -> List[str]:
        ds = bundle["dataset_id"]
        sku_to_cid = bundle["sku_to_cid"]
        out: List[str] = []
        seen = set()
        for raw in basket_items:
            val = str(raw or "").strip()
            if not val:
                continue
            if ds == "basketiq_synthetic":
                if val.startswith("basketiq:"):
                    cid = val
                elif val.upper() in sku_to_cid:
                    cid = sku_to_cid[val.upper()]
                else:
                    cid = f"basketiq:{val}"
            else:
                cid = val if val.startswith("instacart:") else f"instacart:{val}"
            if cid not in seen:
                seen.add(cid)
                out.append(cid)
        return out

    def get_metadata(self, dataset_id: str) -> Dict[str, Any]:
        bundle = self._load_dataset_bundle(dataset_id)
        return {
            "datasetId": bundle["dataset_id"],
            "metadata": bundle["metadata"],
            "componentAvailability": bundle["component_availability"],
            "demoArchetypes": bundle["demo_archetypes"],
        }

    def get_configurations(self) -> Dict[str, Any]:
        return {
            "weightProfiles": {
                k: {
                    "name": v.name,
                    "description": v.description,
                    "weights": v.as_dict(),
                    "configHash": v.config_hash(),
                    "isCalibratedFinding": v.is_calibrated_finding,
                }
                for k, v in WEIGHT_PROFILES.items()
            },
            "modes": ["enhanced_mba", "traditional_mba", "cold_start_contextual", "popularity_fallback"],
            "contextOptions": [
                "period:MORNING",
                "period:AFTERNOON",
                "period:EVENING",
                "period:NIGHT",
                "weekend:WEEKDAY",
                "weekend:WEEKEND",
            ],
        }

    def get_validation_summary(self, dataset_id: str) -> Dict[str, Any]:
        bundle = self._load_dataset_bundle(dataset_id)
        return {
            "datasetId": bundle["dataset_id"],
            "validation": bundle["validation"],
            "ablation": bundle["ablation"],
            "weightSensitivity": bundle["sensitivity"],
        }

    def get_stability_summary(self, dataset_id: str, limit: int = 50) -> Dict[str, Any]:
        bundle = self._load_dataset_bundle(dataset_id)
        rules_sorted = sorted(
            bundle["stability_by_rule"].values(),
            key=lambda r: (
                not bool(r.get("available")),
                -(r.get("score") or -1.0),
                r.get("rule_id", ""),
            ),
        )
        return {
            "datasetId": bundle["dataset_id"],
            "summary": bundle["stability_summary"],
            "rules": rules_sorted[: max(1, min(int(limit), 200))],
        }

    def _build_live_customer_context(
        self,
        customer_id: Optional[str],
        live_history: Optional[Dict[str, Any]],
    ):
        if not customer_id or not live_history:
            return None, None, [], []
        eligible_orders = int(live_history.get("eligibleOrdersCount") or 0)
        if eligible_orders <= 0:
            return None, None, [], []

        days_last = float(live_history.get("daysSinceLastOrder") or 0.0)
        r_score = 5 if days_last <= 7 else (4 if days_last <= 30 else (3 if days_last <= 60 else (2 if days_last <= 90 else 1)))
        cust_prof = {
            "canonical_customer_id": customer_id,
            "total_orders": eligible_orders,
            "total_spend": float(live_history.get("totalSpend") or 0.0),
            "is_live": True,
        }
        rfm_rec = {"canonical_customer_id": customer_id, "r_score": r_score, "rfm_segment": "LIVE_SHOPPER"}

        p_aff = []
        for entry in live_history.get("productHistory") or []:
            cpid = entry.get("canonicalProductId") or (f"basketiq:{entry['sku']}" if entry.get("sku") else None)
            if not cpid:
                continue
            cnt = int(entry.get("orderCount") or 0)
            days = float(entry.get("daysSinceLastPurchase") or 0.0)
            decay = 0.5 ** (max(0.0, days) / 30.0)
            p_aff.append(
                {
                    "canonical_product_id": cpid,
                    "order_count": cnt,
                    "customer_order_frequency": min(1.0, cnt / float(eligible_orders)),
                    "recency_decay_weight": round(decay, 6),
                }
            )

        c_aff = []
        for entry in live_history.get("categoryHistory") or []:
            slug = entry.get("categorySlug")
            if not slug:
                continue
            cnt = int(entry.get("orderCount") or 0)
            c_aff.append(
                {
                    "category_slug": slug,
                    "order_count": cnt,
                    "basket_penetration": min(1.0, cnt / float(eligible_orders)),
                }
            )

        return cust_prof, rfm_rec, p_aff, c_aff

    def recommend(
        self,
        dataset_id: str,
        basket_items: List[str],
        customer_id: Optional[str] = None,
        context_key: Optional[str] = None,
        mode: str = "enhanced_mba",
        weight_profile: str = "balanced",
        custom_weights: Optional[Dict[str, float]] = None,
        limit: int = 4,
        include_admin_breakdown: bool = False,
        active_skus: Optional[Set[str]] = None,
        live_customer_history: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        bundle = self._load_dataset_bundle(dataset_id)
        basket_cids = self._resolve_basket_cids(basket_items, bundle)

        wp_custom: Optional[BVSWeightProfile] = None
        if custom_weights is not None:
            wp_custom = BVSWeightProfile(
                name="custom",
                description="Admin runtime sensitivity test weight vector",
                **custom_weights,
            )

        cust_prof = bundle["profiles_by_cid"].get(customer_id) if customer_id else None
        rfm_rec = bundle["rfm_by_cid"].get(customer_id) if customer_id else None
        p_aff = bundle["cust_prod_aff"].get(customer_id, []) if customer_id else []
        c_aff = bundle["cust_cat_aff"].get(customer_id, []) if customer_id else []
        if cust_prof is None and live_customer_history is not None:
            cust_prof, rfm_rec, p_aff, c_aff = self._build_live_customer_context(customer_id, live_customer_history)
        seg_name = rfm_rec.get("rfm_segment") if rfm_rec else None
        seg_pen = bundle["seg_rfm_penetration"].get(seg_name, {}) if seg_name else {}

        op_ver, op_prov, op_rules = self._load_active_operational_rules(bundle["dataset_id"])
        active_rules = op_rules if op_rules else bundle["rules"]

        res = rank_recommendations(
            basket_canonical_ids=basket_cids,
            rules=active_rules,
            catalogue_by_cid=bundle["catalogue_by_cid"],
            norm_params=bundle["norm_params"],
            stability_by_rule=bundle["stability_by_rule"],
            novelty_catalog=bundle["novelty_catalog"],
            temporal_prod_entries=bundle["temp_prod_entries"],
            temporal_rule_entries=bundle["temp_rule_entries"],
            global_popularity=bundle["global_popularity"],
            dataset_id=bundle["dataset_id"],
            is_synthetic=bundle["is_synthetic"],
            mode=mode,
            weight_profile_name=weight_profile,
            custom_weights=wp_custom,
            canonical_customer_id=customer_id,
            customer_profile=cust_prof,
            rfm_record=rfm_rec,
            customer_prod_affinities=p_aff,
            customer_cat_affinities=c_aff,
            segment_penetration=seg_pen,
            context_key=context_key,
            active_skus=active_skus,
            limit=max(1, min(int(limit), 20)),
            include_admin_breakdown=include_admin_breakdown,
        )
        fallback_used = False
        if op_rules and not res.get("recommendations") and mode != "popularity_fallback":
            res = rank_recommendations(
                basket_canonical_ids=basket_cids,
                rules=bundle["rules"],
                catalogue_by_cid=bundle["catalogue_by_cid"],
                norm_params=bundle["norm_params"],
                stability_by_rule=bundle["stability_by_rule"],
                novelty_catalog=bundle["novelty_catalog"],
                temporal_prod_entries=bundle["temp_prod_entries"],
                temporal_rule_entries=bundle["temp_rule_entries"],
                global_popularity=bundle["global_popularity"],
                dataset_id=bundle["dataset_id"],
                is_synthetic=bundle["is_synthetic"],
                mode=mode,
                weight_profile_name=weight_profile,
                custom_weights=wp_custom,
                canonical_customer_id=customer_id,
                customer_profile=cust_prof,
                rfm_record=rfm_rec,
                customer_prod_affinities=p_aff,
                customer_cat_affinities=c_aff,
                segment_penetration=seg_pen,
                context_key=context_key,
                active_skus=active_skus,
                limit=max(1, min(int(limit), 20)),
                include_admin_breakdown=include_admin_breakdown,
            )
            fallback_used = True
        res["operationalModelVersion"] = op_ver
        res["operationalSourceProvenance"] = op_prov if op_ver else "basketiq_synthetic (frozen research baseline)"
        res["operationalFallbackUsed"] = fallback_used
        return res

    def compare_traditional_vs_enhanced(
        self,
        dataset_id: str,
        basket_items: List[str],
        customer_id: Optional[str] = None,
        context_key: Optional[str] = None,
        weight_profile: str = "balanced",
        custom_weights: Optional[Dict[str, float]] = None,
        limit: int = 6,
    ) -> Dict[str, Any]:
        trad = self.recommend(
            dataset_id=dataset_id,
            basket_items=basket_items,
            customer_id=customer_id,
            context_key=context_key,
            mode="traditional_mba",
            weight_profile=weight_profile,
            custom_weights=custom_weights,
            limit=limit,
            include_admin_breakdown=True,
        )
        enh = self.recommend(
            dataset_id=dataset_id,
            basket_items=basket_items,
            customer_id=customer_id,
            context_key=context_key,
            mode="enhanced_mba",
            weight_profile=weight_profile,
            custom_weights=custom_weights,
            limit=limit,
            include_admin_breakdown=True,
        )
        bundle = self._load_dataset_bundle(dataset_id)
        cust_summary = None
        if customer_id and customer_id in bundle["profiles_by_cid"]:
            p = bundle["profiles_by_cid"][customer_id]
            r = bundle["rfm_by_cid"].get(customer_id, {})
            cust_summary = {
                "canonicalCustomerId": customer_id,
                "historyTier": p.get("history_tier"),
                "totalOrders": p.get("total_orders"),
                "rfmSegment": r.get("rfm_segment"),
                "preferredShoppingPeriod": p.get("preferred_shopping_period"),
            }
        return {
            "datasetId": bundle["dataset_id"],
            "isSynthetic": bundle["is_synthetic"],
            "basketItems": basket_items,
            "customerSummary": cust_summary,
            "contextKey": context_key,
            "weightProfile": enh.get("weightProfile", weight_profile),
            "traditionalRecommendations": trad.get("recommendations", []),
            "enhancedRecommendations": enh.get("recommendations", []),
            "candidateCount": enh.get("candidateCount", 0),
            "matchedRuleCount": enh.get("matchedRuleCount", 0),
        }

    def explain_recommendation(
        self,
        dataset_id: str,
        basket_items: List[str],
        target_item: str,
        customer_id: Optional[str] = None,
        context_key: Optional[str] = None,
        weight_profile: str = "balanced",
        include_admin_breakdown: bool = False,
    ) -> Dict[str, Any]:
        bundle = self._load_dataset_bundle(dataset_id)
        target_cids = self._resolve_basket_cids([target_item], bundle)
        target_cid = target_cids[0] if target_cids else target_item

        res = self.recommend(
            dataset_id=dataset_id,
            basket_items=basket_items,
            customer_id=customer_id,
            context_key=context_key,
            mode="enhanced_mba",
            weight_profile=weight_profile,
            limit=20,
            include_admin_breakdown=include_admin_breakdown,
        )
        matched = [r for r in res.get("recommendations", []) if r["canonicalProductId"] == target_cid or r.get("sku") == target_item]
        if not matched:
            return {
                "found": False,
                "datasetId": bundle["dataset_id"],
                "targetItem": target_item,
                "reason": "No qualifying Phase 4 association rule connects this basket to the requested product.",
            }
        return {
            "found": True,
            "datasetId": bundle["dataset_id"],
            "recommendation": matched[0],
        }

    def benchmark_latency(self, dataset_id: str = "basketiq_synthetic", runs: int = 30) -> Dict[str, Any]:
        self.invalidate_cache(dataset_id)
        t_cold = time.perf_counter()
        bundle = self._load_dataset_bundle(dataset_id)
        cold_ms = (time.perf_counter() - t_cold) * 1000.0

        sample_basket = ["BIQ-001", "BIQ-044"] if dataset_id == "basketiq_synthetic" else []
        if not sample_basket and bundle["rules"]:
            sample_basket = list(bundle["rules"][0]["antecedent"])

        sample_customer = (
            bundle["demo_archetypes"][0]["canonical_customer_id"]
            if bundle.get("demo_archetypes")
            else None
        )
        timings: List[float] = []
        for _ in range(runs):
            t0 = time.perf_counter()
            self.recommend(
                dataset_id=dataset_id,
                basket_items=sample_basket,
                customer_id=sample_customer,
                context_key="period:EVENING" if dataset_id == "basketiq_synthetic" else None,
                limit=5,
                include_admin_breakdown=True,
            )
            timings.append((time.perf_counter() - t0) * 1000.0)

        return {
            "dataset_id": dataset_id,
            "cold_cache_load_ms": round(cold_ms, 2),
            "warmed_query_runs": runs,
            "warmed_median_ms": round(float(np.median(timings)), 3),
            "warmed_p95_ms": round(float(np.percentile(timings, 95)), 3),
            "warmed_max_ms": round(float(np.max(timings)), 3),
        }


enhanced_mba_service = EnhancedMBAService()

