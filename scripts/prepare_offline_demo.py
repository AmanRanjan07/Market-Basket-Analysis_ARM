#!/usr/bin/env python3
"""
BasketIQ Phase 10.1 — Offline Projector Demo Cache Builder
Caches public catalogue, recommendations, and all 3-dataset research
analytics snapshots to BOTH:
  - data/offline_demo/
  - frontend/public/offline_demo/ (served directly by Vite in offline mode)

Usage:
    python scripts/prepare_offline_demo.py
"""

import hashlib
import json
import os
import pathlib
import shutil
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone

ROOT = pathlib.Path(__file__).parent.parent
DATA_OUT_DIR = ROOT / "data" / "offline_demo"
PUBLIC_OUT_DIR = ROOT / "frontend" / "public" / "offline_demo"
DATA_OUT_DIR.mkdir(parents=True, exist_ok=True)
PUBLIC_OUT_DIR.mkdir(parents=True, exist_ok=True)

BACKEND_BASE = os.getenv("BASKETIQ_BACKEND_URL", "http://localhost:8081").rstrip("/")
AI_BASE = os.getenv("BASKETIQ_AI_URL", "http://127.0.0.1:8000").rstrip("/")
INTERNAL_SECRET = os.getenv("AI_INTERNAL_KEY", "test-only-internal-service-secret-key")

DATASETS = ["basketiq_synthetic", "uci_online_retail_ii", "legacy_instacart"]

ENDPOINTS = [
    # ── Spring Boot Public Catalogue & Recommendations ─────────────────────
    ("catalogue_categories", f"{BACKEND_BASE}/api/categories", False),
    ("catalogue_page0", f"{BACKEND_BASE}/api/products?page=0&size=100&sortBy=id&sortDir=asc", False),
    ("catalogue_page1", f"{BACKEND_BASE}/api/products?page=1&size=100&sortBy=id&sortDir=asc", False),
    ("reco_product_1", f"{BACKEND_BASE}/api/recommendations/products/1?limit=4", False),
    ("reco_product_51", f"{BACKEND_BASE}/api/recommendations/products/51?limit=4", False),
    # ── FastAPI Global Research & Assistant Evaluation ─────────────────────
    ("analytics_research_evaluation", f"{AI_BASE}/analytics/research-evaluation", True),
    ("analytics_assistant_evaluation", f"{AI_BASE}/analytics/assistant-evaluation", True),
]

for ds in DATASETS:
    ENDPOINTS.extend([
        (f"analytics_overview_{ds}", f"{AI_BASE}/analytics/overview?datasetId={ds}", True),
        (f"analytics_data_quality_{ds}", f"{AI_BASE}/analytics/data-quality?datasetId={ds}", True),
        (f"analytics_rules_{ds}", f"{AI_BASE}/analytics/rules?datasetId={ds}&algorithm=fpgrowth&page=1&pageSize=15", True),
        (f"analytics_itemsets_{ds}", f"{AI_BASE}/analytics/itemsets?datasetId={ds}&algorithm=fpgrowth&limit=60", True),
        (f"analytics_network_{ds}", f"{AI_BASE}/analytics/network?datasetId={ds}&algorithm=fpgrowth&maxEdges=32", True),
        (f"analytics_customers_{ds}", f"{AI_BASE}/analytics/customers?datasetId={ds}", True),
        (f"analytics_temporal_{ds}", f"{AI_BASE}/analytics/temporal?datasetId={ds}", True),
    ])

# Clean stale json files in output dirs so counts are exact
for d in (DATA_OUT_DIR, PUBLIC_OUT_DIR):
    for old_f in d.glob("*.json"):
        old_f.unlink()

results = []
errors = []

print("\nBasketIQ — Offline Projector Demo Cache Builder")
print("=" * 60)

for name, url, needs_secret in ENDPOINTS:
    headers = {"Accept": "application/json"}
    if needs_secret:
        headers["X-Internal-Secret"] = INTERNAL_SECRET

    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=15) as resp:
            data = resp.read()
        json.loads(data)  # validate JSON
        (DATA_OUT_DIR / f"{name}.json").write_bytes(data)
        (PUBLIC_OUT_DIR / f"{name}.json").write_bytes(data)
        sha = hashlib.sha256(data).hexdigest()[:12]
        size = len(data)
        print(f"  [OK]   {name:<42} {size:>7} B  sha:{sha}")
        results.append({"endpoint": name, "url": url, "size": size, "sha256": sha, "status": "OK"})
    except urllib.error.URLError as e:
        print(f"  [ERR]  {name:<42} UNREACHABLE: {e}")
        errors.append({"endpoint": name, "url": url, "error": str(e)})
    except Exception as e:
        print(f"  [ERR]  {name:<42} ERROR: {e}")
        errors.append({"endpoint": name, "url": url, "error": str(e)})

# ── Verify product images ──────────────────────────────────────────────────
img_dir = ROOT / "frontend" / "public" / "images" / "products"
webp_files = list(img_dir.glob("*.webp"))
svg_files = list(img_dir.glob("BIQ-*.svg"))
placeholder = img_dir / "placeholder.svg"

# ── Check external CDN references ──────────────────────────────────────────
cdn_refs = []
for ext in ("*.jsx", "*.js"):
    for f in (ROOT / "frontend" / "src").rglob(ext):
        text = f.read_text(encoding="utf-8", errors="ignore")
        for cdn in ("cdn.jsdelivr.net", "unpkg.com", "cdnjs.cloudflare.com", "fonts.googleapis.com", "fonts.gstatic.com"):
            if cdn in text:
                cdn_refs.append(f"{f.name}: {cdn}")

index_html = (ROOT / "frontend" / "index.html").read_text(encoding="utf-8", errors="ignore")
for cdn in ("fonts.googleapis.com", "fonts.gstatic.com", "cdn.jsdelivr.net", "unpkg.com"):
    if cdn in index_html:
        cdn_refs.append(f"index.html: {cdn}")

manifest = {
    "generated_at": datetime.now(timezone.utc).isoformat(),
    "backend_base": BACKEND_BASE,
    "ai_base": AI_BASE,
    "datasets": DATASETS,
    "endpoints_cached": len(results),
    "endpoints_failed": len(errors),
    "webp_images": len(webp_files),
    "svg_images": len(svg_files),
    "cdn_refs": cdn_refs,
    "results": results,
    "errors": errors,
}

manifest_bytes = json.dumps(manifest, indent=2).encode("utf-8")
(DATA_OUT_DIR / "offline_cache_manifest.json").write_bytes(manifest_bytes)
(PUBLIC_OUT_DIR / "offline_cache_manifest.json").write_bytes(manifest_bytes)

print(f"\n  Cached snapshots : {len(results)}/{len(ENDPOINTS)} (+ 1 manifest = {len(results)+1} files)")
print(f"  WebP packshots   : {len(webp_files)}/180 | SVG fallbacks: {len(svg_files)}/180")
print(f"  External CDN refs: {len(cdn_refs)}")
print(f"  Output dirs      : {DATA_OUT_DIR} & {PUBLIC_OUT_DIR}")

sys.exit(0 if len(errors) == 0 else 1)
