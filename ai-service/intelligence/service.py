"""
Cached Customer & Temporal Intelligence API Service (Phase 5).
Serves read-only precomputed artifacts safely without running clustering per request.
"""

from pathlib import Path
from typing import Any, Dict, List, Optional

from .artifacts import Phase5ArtifactError, list_phase5_datasets, load_phase5_artifact
from .config import DEFAULT_PHASE5_ARTIFACT_ROOT, VALID_CONTEXT_TYPES, validate_dataset_id
from .relevance import compute_relevance_features, resolve_cold_start_profile


class CustomerIntelligenceService:
    def __init__(self, artifact_root: Optional[Path] = None):
        self.artifact_root = artifact_root or DEFAULT_PHASE5_ARTIFACT_ROOT
        self._cache: Dict[str, Dict[str, Any]] = {}

    def clear_cache(self) -> None:
        self._cache.clear()

    def _get(self, dataset_id: str, filename: str) -> Dict[str, Any]:
        ds = validate_dataset_id(dataset_id)
        key = f"{ds}::{filename}"
        if key not in self._cache:
            self._cache[key] = load_phase5_artifact(ds, filename, artifact_root=self.artifact_root)
        return self._cache[key]

    def available_datasets(self) -> List[Dict[str, Any]]:
        return list_phase5_datasets(artifact_root=self.artifact_root)

    def get_metadata(self, dataset_id: str) -> Dict[str, Any]:
        meta = self._get(dataset_id, "model_metadata.json")
        profiles_doc = self._get(dataset_id, "customer_profiles.json")
        return {
            **meta,
            "history_tiers": profiles_doc.get("history_tiers", {}),
            "profile_summary": profiles_doc.get("summary", {}),
        }

    def get_segments(self, dataset_id: str) -> Dict[str, Any]:
        rfm_doc = self._get(dataset_id, "rfm_segments.json")
        bounds = self._get(dataset_id, "rfm_scoring_boundaries.json")
        demo = self._get(dataset_id, "demo_customer_profiles.json")
        return {
            **rfm_doc,
            "scoring_boundaries": bounds,
            "demo_archetypes": demo.get("archetypes", []),
        }

    def get_segment_detail(self, dataset_id: str, segment_name: str) -> Dict[str, Any]:
        rfm_doc = self._get(dataset_id, "rfm_segments.json")
        seg_aff = self._get(dataset_id, "segment_product_affinity.json")
        summary = next(
            (s for s in rfm_doc.get("segment_summary", []) if s["segment_name"].lower() == segment_name.strip().lower()),
            None,
        )
        if summary is None:
            raise FileNotFoundError(f"RFM segment '{segment_name}' not found")
        exact_name = summary["segment_name"]
        prefs = seg_aff.get("rfm_segments", {}).get(exact_name, {})
        return {
            "dataset_id": dataset_id,
            "segment": summary,
            "preferences": prefs,
        }

    def get_clusters(self, dataset_id: str) -> Dict[str, Any]:
        cl_eval = self._get(dataset_id, "clustering_evaluation.json")
        cl_prof = self._get(dataset_id, "cluster_profiles.json")
        cl_mod = self._get(dataset_id, "clustering_model.json")
        rfm_doc = self._get(dataset_id, "rfm_segments.json")
        return {
            "dataset_id": dataset_id,
            "selected_k": cl_eval.get("selected_k"),
            "selection_metrics": cl_eval.get("selection_metrics"),
            "reconstruction_parity_passed": cl_eval.get("reconstruction_parity_passed"),
            "quality_caveat": cl_eval.get("quality_caveat"),
            "evaluations": cl_eval.get("evaluations", []),
            "cluster_profiles": cl_prof.get("cluster_profiles", []),
            "feature_specs": cl_mod.get("feature_specs", []),
            "rfm_vs_kmeans_comparison": rfm_doc.get("rfm_vs_kmeans_comparison", {}),
        }

    def get_customer_profile(self, dataset_id: str, canonical_customer_id: str) -> Dict[str, Any]:
        if not canonical_customer_id or not canonical_customer_id.strip():
            raise ValueError("canonical_customer_id is required")
        cid = canonical_customer_id.strip()
        if ".." in cid or "/" in cid or "\\" in cid:
            raise ValueError("Invalid canonical_customer_id")

        # Strict namespace isolation check
        if dataset_id == "basketiq_synthetic" and cid.startswith("instacart_legacy:"):
            raise ValueError("Cross-dataset customer namespace mismatch")
        if dataset_id == "legacy_instacart" and cid.startswith("basketiq_synthetic:"):
            raise ValueError("Cross-dataset customer namespace mismatch")

        profiles_doc = self._get(dataset_id, "customer_profiles.json")
        rfm_doc = self._get(dataset_id, "rfm_segments.json")
        cl_assign = self._get(dataset_id, "cluster_assignments.json")
        prod_aff_doc = self._get(dataset_id, "customer_product_affinity.json")
        cat_aff_doc = self._get(dataset_id, "customer_category_affinity.json")

        profile = next(
            (p for p in profiles_doc.get("profiles", []) if p["canonical_customer_id"] == cid),
            None,
        )
        cold_state = resolve_cold_start_profile(cid, profile)
        if profile is None:
            return {
                "dataset_id": dataset_id,
                "found": False,
                "cold_start_state": cold_state,
                "profile": None,
                "top_product_affinities": [],
                "category_affinities": [],
            }

        cl_entry = next(
            (a for a in cl_assign.get("assignments", []) if a["canonical_customer_id"] == cid),
            None,
        )
        return {
            "dataset_id": dataset_id,
            "found": True,
            "is_synthetic": profiles_doc.get("is_synthetic", True),
            "cold_start_state": cold_state,
            "profile": profile,
            "cluster_assignment": cl_entry,
            "top_product_affinities": prod_aff_doc.get("customers", {}).get(cid, [])[:15],
            "category_affinities": cat_aff_doc.get("customers", {}).get(cid, []),
        }

    def get_temporal_summary(self, dataset_id: str) -> Dict[str, Any]:
        return self._get(dataset_id, "temporal_profiles.json")

    def get_temporal_products(
        self,
        dataset_id: str,
        context_type: str = "period",
        context_value: Optional[str] = None,
        limit: int = 20,
    ) -> Dict[str, Any]:
        ctype = context_type.strip().lower()
        if ctype not in VALID_CONTEXT_TYPES:
            raise ValueError(f"Unsupported temporal context_type '{context_type}'")
        doc = self._get(dataset_id, "temporal_product_affinity.json")
        rule_ctx_doc = self._get(dataset_id, "temporal_rule_contexts.json")

        p_rows = [r for r in doc.get("product_affinities", []) if r.get("context_type") == ctype]
        c_rows = [r for r in doc.get("category_affinities", []) if r.get("context_type") == ctype]
        if context_value:
            cval_upper = context_value.strip().upper()
            p_rows = [r for r in p_rows if str(r.get("context_value", "")).upper() == cval_upper]
            c_rows = [r for r in c_rows if str(r.get("context_value", "")).upper() == cval_upper]

        return {
            "dataset_id": dataset_id,
            "context_type": ctype,
            "context_value": context_value,
            "product_affinities": p_rows[:limit],
            "category_affinities": c_rows[:limit],
            "rule_contexts_sample": rule_ctx_doc.get("rules", [])[:limit],
        }

    def compute_candidate_relevance(
        self,
        dataset_id: str,
        canonical_customer_id: Optional[str],
        candidate_product_ids: List[str],
        context_type: Optional[str] = None,
        context_value: Optional[str] = None,
    ) -> Dict[str, Any]:
        profiles_doc = self._get(dataset_id, "customer_profiles.json")
        prod_aff_doc = self._get(dataset_id, "customer_product_affinity.json")
        cat_aff_doc = self._get(dataset_id, "customer_category_affinity.json")
        seg_aff_doc = self._get(dataset_id, "segment_product_affinity.json")
        cl_assign = self._get(dataset_id, "cluster_assignments.json")
        temp_aff_doc = self._get(dataset_id, "temporal_product_affinity.json")

        cid = canonical_customer_id.strip() if canonical_customer_id else None
        profile = next((p for p in profiles_doc.get("profiles", []) if p["canonical_customer_id"] == cid), None) if cid else None
        c_prods = prod_aff_doc.get("customers", {}).get(cid, []) if cid else []
        c_cats = cat_aff_doc.get("customers", {}).get(cid, []) if cid else []

        # Lookup product category slugs cleanly
        product_lookup: Dict[str, Dict[str, Any]] = {}
        for item in prod_aff_doc.get("global_product_popularity", []):
            product_lookup[item["canonical_product_id"]] = item

        # Segment penetration lookup via cluster or global popularity
        cl_entry = next((a for a in cl_assign.get("assignments", []) if a["canonical_customer_id"] == cid), None) if cid else None
        seg_pen: Dict[str, float] = {}
        if cl_entry:
            cl_key = f"cluster_{cl_entry['cluster_id']}:{cl_entry['cluster_label']}"
            seg_pen = seg_aff_doc.get("kmeans_clusters", {}).get(cl_key, {}).get("product_penetration", {})
        if not seg_pen:
            seg_pen = {g["canonical_product_id"]: g["basket_penetration"] for g in prod_aff_doc.get("global_product_popularity", [])}

        # Enrich product_lookup category_slug from Phase 3/4 catalogue or loader if needed
        t_ctx_map: Dict[str, Dict[str, Any]] = {}
        if context_type and context_value:
            ct = context_type.strip().lower()
            cv = context_value.strip().upper()
            for r in temp_aff_doc.get("product_affinities", []):
                if r.get("context_type") == ct and str(r.get("context_value", "")).upper() == cv:
                    t_ctx_map[r["canonical_product_id"]] = r

        return compute_relevance_features(
            candidate_product_ids=candidate_product_ids,
            canonical_customer_id=cid,
            profile=profile,
            rfm_record=None,
            customer_prod_affinities=c_prods,
            customer_cat_affinities=c_cats,
            segment_product_penetration=seg_pen,
            product_lookup=product_lookup,
            context_temporal_affinities=t_ctx_map,
        )


intelligence_service = CustomerIntelligenceService()
