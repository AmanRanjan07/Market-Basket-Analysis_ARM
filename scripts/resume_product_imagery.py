"""Resumable Prioritized Phase 9.2 Image Generation Workflow (Option 1 — Quota Recovery).

Usage inside `run_workflow`:
- Reads `data/manifests/product_imagery_progress_manifest.json`.
- Filters strictly to `generationStatus != "COMPLETED_VERIFIED"`.
- Orders strictly by `(priorityTier, sku)`:
  1. Homepage representatives -> 2. Faculty demo -> 3. FBT association rules
  -> 4. Meal-to-Cart demo -> 5. Remaining catalogue.
- Runs small paced batches (`chunk_size=3`, `pause_sec=4.0`).
- Stops immediately when hard `429 RESOURCE_EXHAUSTED / QUOTA_EXHAUSTED` is encountered (zero retries).
- Preserves raw JPG under `data/assets_staging/raw_packshots/<SKU>.jpg`, converts to WebP
  under `frontend/public/images/products/<SKU>.webp`, and updates manifests + catalogue atomically.
"""
import asyncio
import json
import pathlib
import shutil
import subprocess
from datetime import datetime, timezone

REPO_ROOT = pathlib.Path(WORKSPACES[0]) if WORKSPACES else pathlib.Path.cwd()
VENV_PYTHON = REPO_ROOT / "ai-service" / ".venv" / "Scripts" / "python.exe"
PROGRESS_MANIFEST_PATH = REPO_ROOT / "data" / "manifests" / "product_imagery_progress_manifest.json"
ASSET_MANIFEST_PATH = REPO_ROOT / "data" / "manifests" / "product_asset_manifest.json"
CATALOGUE_PATH = REPO_ROOT / "backend" / "src" / "main" / "resources" / "catalogue" / "basketiq_catalogue_v1.json"
RAW_ARCHIVE_DIR = REPO_ROOT / "data" / "assets_staging" / "raw_packshots"
PRODUCTS_PUBLIC_DIR = REPO_ROOT / "frontend" / "public" / "images" / "products"

max_items = int(args.get("max_items", 12))
chunk_size = int(args.get("chunk_size", 3))
pause_sec = float(args.get("pause_sec", 4.0))

manifest = json.loads(PROGRESS_MANIFEST_PATH.read_text(encoding="utf-8"))
catalogue = json.loads(CATALOGUE_PATH.read_text(encoding="utf-8"))
asset_manifest = json.loads(ASSET_MANIFEST_PATH.read_text(encoding="utf-8"))

by_sku_prog = {x["sku"]: x for x in manifest["items"]}
by_sku_cat = {x["sku"]: x for x in catalogue["products"]}
by_sku_asset = {x["sku"]: x for x in asset_manifest["items"]}

storefront_only = bool(args.get("storefront_only", True))

pending = sorted(
    [
        x for x in manifest["items"]
        if x["generationStatus"] != "COMPLETED_VERIFIED"
        and (not storefront_only or by_sku_cat.get(x["sku"], {}).get("storefrontVisible", True))
    ],
    key=lambda x: (x["priorityTier"], x["sku"]),
)[:max_items]

schema = {
    "type": "object",
    "properties": {
        "sku": {"type": "string"},
        "image_path": {"type": "string"},
        "verified": {"type": "boolean"},
        "quota_exhausted": {"type": "boolean"},
        "quota_reset_timestamp": {"type": "string"},
        "notes": {"type": "string"}
    },
    "required": ["sku", "image_path", "verified", "quota_exhausted"]
}


def build_agent_prompt(entry):
    safe_name = f"packshot_{entry['sku'].lower().replace('-', '_')}"
    return f"""Generate ONE square 1:1 photorealistic commercial studio packshot (`AspectRatio: "1:1"`, `ImageName: "{safe_name}"`).

{entry['generationPrompt']}

Strict Rules:
- Do NOT retry if `generate_image` returns a `429 RESOURCE_EXHAUSTED` / `QUOTA_EXHAUSTED` error; immediately call `finish` with `quota_exhausted: true`, `verified: false`, `image_path: ""`, `quota_reset_timestamp: "<timestamp or delay from error>"`, and `notes: "<error summary>"`.
- Otherwise inspect the generated image visually to confirm exact spelling of Brand ("{entry['brand']}"), Product Name ("{entry['productName']}"), and Pack Size ("{entry['unit']}"), regenerating once if garbled, then call `finish` with `verified: true`, `quota_exhausted: false`, `image_path: "<exact path>"`, and `notes: "<visual check>"`."""


phase(f"Resume Packshots (Up to {len(pending)} Priority SKUs, chunk={chunk_size})")
quota_hit = False
newly_completed = []

for i in range(0, len(pending), chunk_size):
    chunk = pending[i : i + chunk_size]
    log(f"Chunk {i // chunk_size + 1}: {[x['sku'] for x in chunk]}")
    results = await parallel(
        chunk,
        lambda entry: agent(
            prompt=build_agent_prompt(entry),
            schema=schema,
            role=f"Packshot {entry['sku']} (T{entry['priorityTier']})",
            type_name="image-generator"
        )
    )
    for idx, res in enumerate(results):
        sku = chunk[idx]["sku"]
        entry = by_sku_prog[sku]
        src_str = str(res.get("image_path") or "").strip()
        if src_str and pathlib.Path(src_str).exists() and res.get("verified"):
            src_jpg = pathlib.Path(src_str)
            archived_jpg = RAW_ARCHIVE_DIR / f"{sku}.jpg"
            webp_path = PRODUCTS_PUBLIC_DIR / f"{sku}.webp"
            shutil.copy2(src_jpg, archived_jpg)
            conv = subprocess.run(
                [
                    str(VENV_PYTHON),
                    "-c",
                    (
                        "import sys; from PIL import Image; "
                        "im = Image.open(sys.argv[1]).convert('RGB'); "
                        "im.save(sys.argv[2], format='WEBP', quality=84, method=6); "
                        "print(f'{im.size[0]}x{im.size[1]}')"
                    ),
                    str(archived_jpg),
                    str(webp_path),
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            w_str, h_str = conv.stdout.strip().splitlines()[-1].split("x")
            w, h = int(w_str), int(h_str)
            raw_sz = archived_jpg.stat().st_size
            webp_sz = webp_path.stat().st_size

            entry["generationStatus"] = "COMPLETED_VERIFIED"
            entry["originalImagePath"] = f"data/assets_staging/raw_packshots/{sku}.jpg"
            entry["optimizedImagePath"] = f"frontend/public/images/products/{sku}.webp"
            entry["publicImageUrl"] = f"/images/products/{sku}.webp"
            entry["visualVerificationStatus"] = "VISUALLY_VERIFIED"
            entry["imageDimensions"] = f"{w}x{h}"
            entry["originalBytes"] = raw_sz
            entry["optimizedBytes"] = webp_sz
            entry["failureReason"] = None
            entry["quotaResetTimeStamp"] = None

            by_sku_cat[sku]["imageUrl"] = f"/images/products/{sku}.webp"
            a_item = by_sku_asset[sku]
            a_item["imageFilename"] = f"{sku}.webp"
            a_item["publicPath"] = f"/images/products/{sku}.webp"
            a_item["imageOrigin"] = "GENERATED_STUDIO_PACKSHOT"
            a_item["dimensions"] = f"{w}x{h}"
            a_item["fileSizeBytes"] = webp_sz
            a_item["visualReviewStatus"] = "APPROVED"
            a_item["limitations"] = "Fictional brand packaging for academic showcase."
            newly_completed.append(sku)
        else:
            entry["retryCount"] = int(entry.get("retryCount", 0)) + 1
            entry["failureReason"] = res.get("notes") or "Generation failed"
            if res.get("quota_reset_timestamp"):
                entry["quotaResetTimeStamp"] = res["quota_reset_timestamp"]
            if res.get("quota_exhausted"):
                quota_hit = True
                if res.get("quota_reset_timestamp"):
                    manifest["quotaResetTimeStamp"] = res["quota_reset_timestamp"]

    completed_skus = [x["sku"] for x in manifest["items"] if x["generationStatus"] == "COMPLETED_VERIFIED"]
    manifest["generatedAtUtc"] = datetime.now(timezone.utc).isoformat()
    manifest["completedPhotorealisticCount"] = len(completed_skus)
    manifest["remainingPendingCount"] = len(manifest["items"]) - len(completed_skus)
    manifest["completedSkus"] = completed_skus
    raw_tot = sum(int(x.get("originalBytes") or 0) for x in manifest["items"] if x["generationStatus"] == "COMPLETED_VERIFIED")
    webp_tot = sum(int(x.get("optimizedBytes") or 0) for x in manifest["items"] if x["generationStatus"] == "COMPLETED_VERIFIED")
    manifest["optimizationStats"] = {
        "rawJpgTotalBytes": raw_tot,
        "optimizedWebpTotalBytes": webp_tot,
        "compressionReductionPct": round((1.0 - (webp_tot / max(raw_tot, 1))) * 100.0, 2),
    }

    PROGRESS_MANIFEST_PATH.write_text(json.dumps(manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    CATALOGUE_PATH.write_text(json.dumps(catalogue, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    asset_manifest["generatedAtUtc"] = manifest["generatedAtUtc"]
    asset_manifest["photorealisticWebpCount"] = len(completed_skus)
    asset_manifest["svgFallbackCount"] = len(manifest["items"]) - len(completed_skus)
    ASSET_MANIFEST_PATH.write_text(json.dumps(asset_manifest, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    if quota_hit:
        log("Hard quota limit reached; stopping immediately with zero retries.")
        break
    if i + chunk_size < len(pending) and pause_sec > 0:
        await asyncio.sleep(pause_sec)

print(json.dumps({
    "newly_completed": newly_completed,
    "completed_total": manifest["completedPhotorealisticCount"],
    "remaining_pending": manifest["remainingPendingCount"],
    "stopped_for_quota": quota_hit,
    "quota_reset_timestamp": manifest.get("quotaResetTimeStamp"),
}, indent=2))
