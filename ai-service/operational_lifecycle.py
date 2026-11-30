"""Controlled Operational Model Refresh & Versioning Lifecycle (Phase 12).

Strictly isolated under `data/artifacts/operational/` so frozen Phase 9/9.1
academic research artifacts (`data/artifacts/phase4..phase9_uci/`) are NEVER modified.
"""

from __future__ import annotations

import hashlib
import json
import os
import threading
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Dict, List, Optional
from zoneinfo import ZoneInfo

import requests

from mining.association_rules import generate_association_rules
from mining.config import MiningConfig
from mining.eclat import mine_frequent_itemsets_eclat
from mining.fp_growth import mine_frequent_itemsets_fpgrowth

ROOT_DIR = Path(__file__).resolve().parents[1]
OPERATIONAL_DIR = ROOT_DIR / "data" / "artifacts" / "operational"
VERSIONS_DIR = OPERATIONAL_DIR / "versions"
REGISTRY_PATH = OPERATIONAL_DIR / "registry.json"
IST_TZ = ZoneInfo("Asia/Kolkata")

EXCLUDED_ORDER_STATUSES = {"CANCELLED", "PAYMENT_FAILED", "PENDING_PAYMENT", "REFUNDED", "RETURNED"}
ELIGIBLE_ORDER_STATUSES = {"CONFIRMED", "SHIPPED", "DELIVERED"}


def _sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def _atomic_write_json(path: Path, payload: Dict[str, Any]) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    raw = json.dumps(payload, indent=2, ensure_ascii=False).encode("utf-8")
    tmp = path.with_suffix(".tmp")
    tmp.write_bytes(raw)
    tmp.replace(path)
    return _sha256_bytes(raw)


class OperationalModelManager:
    """Thread-safe manager for operational model ingestion, mining, versioning, and rollback."""

    def __init__(self, base_dir: Optional[Path] = None, min_transactions: int = 20) -> None:
        self.base_dir = base_dir or OPERATIONAL_DIR
        self.versions_dir = self.base_dir / "versions"
        self.registry_path = self.base_dir / "registry.json"
        self.min_transactions = min_transactions
        self._lock = threading.Lock()

    def _load_registry(self) -> Dict[str, Any]:
        if not self.registry_path.exists():
            return {
                "activeVersion": None,
                "previousVersion": None,
                "fallbackBaseline": "basketiq_synthetic (frozen research baseline)",
                "lastRefreshStatus": "NEVER_RUN",
                "lastRefreshAt": None,
                "lastFailureReason": None,
                "versions": {},
            }
        return json.loads(self.registry_path.read_text(encoding="utf-8"))

    def get_status(self) -> Dict[str, Any]:
        reg = self._load_registry()
        active_id = reg.get("activeVersion")
        active_meta = reg.get("versions", {}).get(active_id) if active_id else None
        return {
            "activeVersion": active_id,
            "previousVersion": reg.get("previousVersion"),
            "fallbackBaseline": reg.get("fallbackBaseline"),
            "lastRefreshStatus": reg.get("lastRefreshStatus", "NEVER_RUN"),
            "lastRefreshAt": reg.get("lastRefreshAt"),
            "lastFailureReason": reg.get("lastFailureReason"),
            "activeMetadata": active_meta,
            "availableVersions": sorted(reg.get("versions", {}).keys(), reverse=True),
        }

    def fetch_live_orders_from_backend(self) -> List[Dict[str, Any]]:
        base_url = os.getenv("BACKEND_INTERNAL_URL", "http://127.0.0.1:8081/api/internal").rstrip("/")
        secret = os.getenv("INTERNAL_SERVICE_SECRET", "dev-internal-secret-change-me")
        headers = {"X-Internal-Secret": secret}
        orders: List[Dict[str, Any]] = []
        page = 0
        while True:
            resp = requests.get(
                f"{base_url}/analytics/orders",
                params={"page": page, "size": 200},
                headers=headers,
                timeout=5,
            )
            resp.raise_for_status()
            data = resp.json().get("data", {})
            batch = data.get("orders", [])
            orders.extend(batch)
            if data.get("last", True) or not batch:
                break
            page += 1
        return orders

    def ingest_and_clean_orders(self, raw_orders: List[Dict[str, Any]]) -> Dict[str, Any]:
        seen_tx_ids = set()
        clean_baskets: List[List[str]] = []
        clean_records: List[Dict[str, Any]] = []
        excluded_count = 0
        duplicate_count = 0
        invalid_count = 0

        for ord_row in raw_orders:
            tx_id = str(ord_row.get("canonicalTransactionId") or ord_row.get("orderNumber") or "").strip()
            cust_id = str(ord_row.get("canonicalCustomerId") or "").strip()
            status = str(ord_row.get("orderStatus") or "").strip().upper()
            if not tx_id or not cust_id:
                invalid_count += 1
                continue
            if tx_id in seen_tx_ids:
                duplicate_count += 1
                continue
            seen_tx_ids.add(tx_id)

            if status in EXCLUDED_ORDER_STATUSES or (status and status not in ELIGIBLE_ORDER_STATUSES):
                excluded_count += 1
                continue

            skus: List[str] = []
            for item in ord_row.get("items") or []:
                sku = str(item.get("sku") or "").strip()
                qty = int(item.get("quantity") or 0)
                if sku.startswith("BIQ-") and qty > 0:
                    cpid = f"basketiq:{sku}"
                    if cpid not in skus:
                        skus.append(cpid)
            if not skus:
                invalid_count += 1
                continue

            created_raw = ord_row.get("createdAt")
            period_key = "period:AFTERNOON"
            if created_raw:
                try:
                    dt = datetime.fromisoformat(str(created_raw).replace("Z", "+00:00"))
                    if dt.tzinfo is None:
                        dt = dt.replace(tzinfo=IST_TZ)
                    hr = dt.astimezone(IST_TZ).hour
                    if 6 <= hr <= 11:
                        period_key = "period:MORNING"
                    elif 12 <= hr <= 16:
                        period_key = "period:AFTERNOON"
                    elif 17 <= hr <= 20:
                        period_key = "period:EVENING"
                    else:
                        period_key = "period:NIGHT"
                except Exception:
                    pass

            clean_baskets.append(skus)
            clean_records.append(
                {
                    "canonicalTransactionId": tx_id,
                    "canonicalCustomerId": cust_id,
                    "items": skus,
                    "totalAmount": float(ord_row.get("totalAmount") or 0.0),
                    "contextKey": period_key,
                }
            )

        return {
            "rawCount": len(raw_orders),
            "eligibleCount": len(clean_records),
            "excludedCount": excluded_count,
            "duplicateCount": duplicate_count,
            "invalidCount": invalid_count,
            "baskets": clean_baskets,
            "records": clean_records,
        }

    def refresh(
        self,
        raw_orders: Optional[List[Dict[str, Any]]] = None,
        min_support: float = 0.05,
        min_confidence: float = 0.20,
    ) -> Dict[str, Any]:
        if not self._lock.acquire(blocking=False):
            return {
                "refreshed": False,
                "status": "CONCURRENT_REFRESH_BLOCKED",
                "reason": "An operational model refresh is already in progress.",
                **self.get_status(),
            }
        try:
            reg = self._load_registry()
            now_utc = datetime.now(timezone.utc).isoformat()
            if raw_orders is None:
                try:
                    raw_orders = self.fetch_live_orders_from_backend()
                except Exception as exc:
                    reg["lastRefreshStatus"] = "FAILED_INGESTION"
                    reg["lastRefreshAt"] = now_utc
                    reg["lastFailureReason"] = f"Failed to fetch live orders: {exc}"
                    _atomic_write_json(self.registry_path, reg)
                    return {"refreshed": False, "status": "FAILED_INGESTION", "reason": reg["lastFailureReason"], **self.get_status()}

            cleaned = self.ingest_and_clean_orders(raw_orders)
            n_elig = cleaned["eligibleCount"]
            if n_elig < self.min_transactions:
                reason = (
                    f"Insufficient eligible completed live orders ({n_elig} < {self.min_transactions} minimum). "
                    "Retaining last-known-good operational model / frozen research fallback without fabricating rules."
                )
                reg["lastRefreshStatus"] = "INSUFFICIENT_VOLUME"
                reg["lastRefreshAt"] = now_utc
                reg["lastFailureReason"] = reason
                _atomic_write_json(self.registry_path, reg)
                return {
                    "refreshed": False,
                    "status": "INSUFFICIENT_VOLUME",
                    "reason": reason,
                    "ingestionSummary": {k: v for k, v in cleaned.items() if k not in ("baskets", "records")},
                    **self.get_status(),
                }

            baskets = cleaned["baskets"]
            cfg = MiningConfig(min_support=min_support, min_confidence=min_confidence)
            _, fp_counts, _ = mine_frequent_itemsets_fpgrowth(baskets, cfg)
            _, ec_counts, _ = mine_frequent_itemsets_eclat(baskets, cfg)
            fp_rules, _ = generate_association_rules(fp_counts, len(baskets), cfg)
            ec_rules, _ = generate_association_rules(ec_counts, len(baskets), cfg)

            # Build customer behavioral summary
            cust_stats: Dict[str, Dict[str, Any]] = {}
            for rec in cleaned["records"]:
                cid = rec["canonicalCustomerId"]
                entry = cust_stats.setdefault(cid, {"canonical_customer_id": cid, "total_orders": 0, "total_spend": 0.0})
                entry["total_orders"] += 1
                entry["total_spend"] = round(entry["total_spend"] + rec["totalAmount"], 2)

            version_id = f"op-{datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')}-{uuid.uuid4().hex[:6]}"
            vdir = self.versions_dir / version_id
            vdir.mkdir(parents=True, exist_ok=True)

            fp_hash = _atomic_write_json(vdir / "fp_growth_rules.json", {"versionId": version_id, "rules": fp_rules})
            ec_hash = _atomic_write_json(vdir / "eclat_rules.json", {"versionId": version_id, "rules": ec_rules})
            cust_hash = _atomic_write_json(vdir / "customer_profiles.json", {"versionId": version_id, "profiles": list(cust_stats.values())})

            meta = {
                "versionId": version_id,
                "createdAtUtc": now_utc,
                "sourceProvenance": "LIVE_APPLICATION_ORDERS",
                "eligibleTransactionCount": n_elig,
                "excludedCount": cleaned["excludedCount"],
                "duplicateCount": cleaned["duplicateCount"],
                "invalidCount": cleaned["invalidCount"],
                "itemsetCount": len(fp_counts),
                "fpRuleCount": len(fp_rules),
                "eclatRuleCount": len(ec_rules),
                "customerProfileCount": len(cust_stats),
                "validationPassed": len(fp_counts) == len(ec_counts) and len(fp_rules) == len(ec_rules),
                "artifactHashes": {
                    "fp_growth_rules.json": fp_hash,
                    "eclat_rules.json": ec_hash,
                    "customer_profiles.json": cust_hash,
                },
            }
            _atomic_write_json(vdir / "manifest.json", meta)

            prev = reg.get("activeVersion")
            reg["previousVersion"] = prev
            reg["activeVersion"] = version_id
            reg["lastRefreshStatus"] = "SUCCESS"
            reg["lastRefreshAt"] = now_utc
            reg["lastFailureReason"] = None
            reg.setdefault("versions", {})[version_id] = meta
            _atomic_write_json(self.registry_path, reg)

            return {"refreshed": True, "status": "SUCCESS", **self.get_status()}
        finally:
            self._lock.release()

    def rollback(self) -> Dict[str, Any]:
        with self._lock:
            reg = self._load_registry()
            prev = reg.get("previousVersion")
            if not prev or prev not in reg.get("versions", {}):
                return {
                    "rolledBack": False,
                    "status": "NO_PREVIOUS_VERSION",
                    "reason": "No previous operational model version is available for rollback.",
                    **self.get_status(),
                }
            current = reg.get("activeVersion")
            reg["activeVersion"] = prev
            reg["previousVersion"] = current
            reg["lastRefreshStatus"] = "ROLLED_BACK"
            reg["lastFailureReason"] = None
            _atomic_write_json(self.registry_path, reg)
            return {"rolledBack": True, "status": "ROLLED_BACK", **self.get_status()}
