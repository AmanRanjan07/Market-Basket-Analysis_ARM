"""Phase 9.2 Checkpoint Builder:
1. Preserves high-res 1024x1024 generated packshots under data/assets_staging/raw_packshots/.
2. Optimizes verified packshots to WebP under frontend/public/images/products/BIQ-XXX.webp.
3. Computes 5-tier resumption priority across all 180 SKUs.
4. Writes persistent progress manifest (data/manifests/product_imagery_progress_manifest.json),
   updated asset manifest, and progressive basketiq_catalogue_v1.json updates.
"""
from __future__ import annotations

import json
import pathlib
import shutil
from datetime import datetime, timezone
from PIL import Image

REPO_ROOT = pathlib.Path(__file__).resolve().parents[1]
CATALOGUE_PATH = REPO_ROOT / "backend" / "src" / "main" / "resources" / "catalogue" / "basketiq_catalogue_v1.json"
PHASE4_RULES_PATH = REPO_ROOT / "data" / "artifacts" / "phase4" / "basketiq_synthetic" / "fp_growth" / "association_rules.json"
PRODUCTS_PUBLIC_DIR = REPO_ROOT / "frontend" / "public" / "images" / "products"
RAW_ARCHIVE_DIR = REPO_ROOT / "data" / "assets_staging" / "raw_packshots"
PROGRESS_MANIFEST_PATH = REPO_ROOT / "data" / "manifests" / "product_imagery_progress_manifest.json"
ASSET_MANIFEST_PATH = REPO_ROOT / "data" / "manifests" / "product_asset_manifest.json"

PROMPTS_SCRATCH = pathlib.Path(
    "C:/Users/91799/.gemini/antigravity/brain/b0b85a90-b75f-40d9-8ce8-6e48a0167fcc/scratch/sku_prompts_180.json"
)
RESULTS_SCRATCH = pathlib.Path(
    "C:/Users/91799/.gemini/antigravity/brain/b0b85a90-b75f-40d9-8ce8-6e48a0167fcc/scratch/generated_wave_results.json"
)

QUOTA_RESET_ISO = "2026-11-26T16:14:24Z"

# 12 Homepage representative SKUs across all 10 categories (reusing verified SKUs cleanly where representative)
TIER1_HOMEPAGE_SKUS = {
    "BIQ-001", "BIQ-011", "BIQ-026", "BIQ-051", "BIQ-071", "BIQ-095",
    "BIQ-111", "BIQ-126", "BIQ-146", "BIQ-161", "BIQ-176", "BIQ-047",
}

# Faculty demo anchor & cart staples
TIER2_FACULTY_DEMO_SKUS = {
    "BIQ-002", "BIQ-003", "BIQ-005", "BIQ-052", "BIQ-054", "BIQ-076",
    "BIQ-091", "BIQ-097", "BIQ-098", "BIQ-127", "BIQ-166", "BIQ-173",
}

# Meal-to-Cart demo ingredients (Dal Tadka, Paneer Makhani, Breakfast, Aloo Matar, etc.)
TIER4_MEAL_DEMO_SKUS = {
    "BIQ-012", "BIQ-013", "BIQ-014", "BIQ-020", "BIQ-060", "BIQ-062",
    "BIQ-080", "BIQ-092", "BIQ-099", "BIQ-100", "BIQ-101", "BIQ-108",
    "BIQ-118", "BIQ-162", "BIQ-177", "BIQ-178", "BIQ-179", "BIQ-180",
}


def load_fbt_rule_skus() -> set[str]:
    skus: set[str] = set()
    if PHASE4_RULES_PATH.exists():
        rules_doc = json.loads(PHASE4_RULES_PATH.read_text(encoding="utf-8"))
        for r in rules_doc.get("rules", []):
            for key in ("antecedent", "consequent"):
                for cid in r.get(key, []):
                    skus.add(str(cid).split(":")[-1])
    return skus


def build_prompt_text(item: dict) -> str:
    safe_img = f"packshot_{item['sku'].lower().replace('-', '_')}"
    return (
        f'Generate ONE square 1:1 photorealistic commercial Indian supermarket studio packshot '
        f'(`AspectRatio: "1:1"`, `ImageName: "{safe_img}"`).\n'
        f'- Brand Name: "{item["brand"]}"\n'
        f'- Product Name: "{item["productName"]}"\n'
        f'- Pack Size: "{item["unit"]}"\n'
        f'- Physical Packaging Shape: {item["packagingSpec"]}\n'
        f'- Brand Design Language: {item["brandDesignLanguage"]}\n'
        f'- Product Essence: {item["description"]}\n'
        f'- Studio Composition: Centered product (~80% frame, 3/4 angle), warm off-white backdrop (#F7F6F1), '
        f'soft diffused lightbox lighting, soft grounded shadow, no props/price tags/SKU codes/watermarks.'
    )


def main() -> None:
    RAW_ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
    PRODUCTS_PUBLIC_DIR.mkdir(parents=True, exist_ok=True)

    catalogue = json.loads(CATALOGUE_PATH.read_text(encoding="utf-8"))
    prompt_items = json.loads(PROMPTS_SCRATCH.read_text(encoding="utf-8"))
    prompt_map = {x["sku"]: x for x in prompt_items}

    verified_results = {}
    if RESULTS_SCRATCH.exists():
        for r in json.loads(RESULTS_SCRATCH.read_text(encoding="utf-8")):
            p = str(r.get("image_path") or "").strip()
            if p and pathlib.Path(p).exists():
                verified_results[r["sku"]] = r

    fbt_skus = load_fbt_rule_skus()
    raw_total_bytes = 0
    webp_total_bytes = 0
    verified_skus: list[str] = []

    progress_entries = []
    asset_entries = []

    for prod in catalogue["products"]:
        sku = prod["sku"]
        pinfo = prompt_map[sku]
        display_name = pinfo["productName"]

        if sku in TIER1_HOMEPAGE_SKUS:
            tier, tier_label = 1, "Tier 1 — Homepage Representative"
        elif sku in TIER2_FACULTY_DEMO_SKUS:
            tier, tier_label = 2, "Tier 2 — Faculty Demonstration"
        elif sku in fbt_skus:
            tier, tier_label = 3, "Tier 3 — Frequently Bought Together / Association Rules"
        elif sku in TIER4_MEAL_DEMO_SKUS:
            tier, tier_label = 4, "Tier 4 — Meal-to-Cart Demonstration"
        else:
            tier, tier_label = 5, "Tier 5 — Remaining Catalogue"

        if sku in verified_results:
            src_jpg = pathlib.Path(verified_results[sku]["image_path"])
            archived_jpg = RAW_ARCHIVE_DIR / f"{sku}.jpg"
            if src_jpg.resolve() != archived_jpg.resolve():
                shutil.copy2(src_jpg, archived_jpg)

            webp_path = PRODUCTS_PUBLIC_DIR / f"{sku}.webp"
            with Image.open(archived_jpg) as im:
                rgb = im.convert("RGB")
                # Keep native 1024x1024 crisp high-res studio canvas in WebP (method=6, quality=84)
                rgb.save(webp_path, format="WEBP", quality=84, method=6)
                w, h = rgb.size

            raw_sz = archived_jpg.stat().st_size
            webp_sz = webp_path.stat().st_size
            raw_total_bytes += raw_sz
            webp_total_bytes += webp_sz
            verified_skus.append(sku)

            # Update authoritative catalogue imageUrl progressively
            prod["imageUrl"] = f"/images/products/{sku}.webp"

            progress_entries.append({
                "sku": sku,
                "productName": display_name,
                "fullName": prod["name"],
                "brand": prod["brand"],
                "categorySlug": prod["categorySlug"],
                "subcategory": prod["subcategory"],
                "unit": prod["unit"],
                "priorityTier": tier,
                "priorityLabel": tier_label,
                "generationPrompt": build_prompt_text(pinfo),
                "generationStatus": "COMPLETED_VERIFIED",
                "originalImagePath": f"data/assets_staging/raw_packshots/{sku}.jpg",
                "optimizedImagePath": f"frontend/public/images/products/{sku}.webp",
                "publicImageUrl": f"/images/products/{sku}.webp",
                "visualVerificationStatus": "VISUALLY_VERIFIED",
                "imageDimensions": f"{w}x{h}",
                "originalBytes": raw_sz,
                "optimizedBytes": webp_sz,
                "retryCount": 0,
                "failureReason": None,
                "quotaResetTimeStamp": None,
            })
            asset_entries.append({
                "sku": sku,
                "productName": prod["name"],
                "brand": prod["brand"],
                "categorySlug": prod["categorySlug"],
                "imageFilename": f"{sku}.webp",
                "publicPath": f"/images/products/{sku}.webp",
                "imageOrigin": "GENERATED_STUDIO_PACKSHOT",
                "generatedOrLicensed": "Generated original fictional FMCG packshot (built-in image-generator)",
                "usageRights": "Project-owned illustrative packaging for BasketIQ academic demonstration (no commercial claims)",
                "dimensions": f"{w}x{h}",
                "fileSizeBytes": webp_sz,
                "altText": f"{prod['name']} by {prod['brand']}",
                "visualReviewStatus": "APPROVED",
                "limitations": "Fictional brand packaging for academic showcase.",
            })
        else:
            svg_rel = f"/images/products/{sku}.svg"
            prod["imageUrl"] = svg_rel
            svg_file = PRODUCTS_PUBLIC_DIR / f"{sku}.svg"
            svg_sz = svg_file.stat().st_size if svg_file.exists() else 0

            attempted_quota = sku in {"BIQ-002", "BIQ-003", "BIQ-005", "BIQ-007", "BIQ-008", "BIQ-009", "BIQ-012", "BIQ-014", "BIQ-015", "BIQ-016", "BIQ-017", "BIQ-019", "BIQ-020", "BIQ-021", "BIQ-022", "BIQ-023", "BIQ-024", "BIQ-025"}
            progress_entries.append({
                "sku": sku,
                "productName": display_name,
                "fullName": prod["name"],
                "brand": prod["brand"],
                "categorySlug": prod["categorySlug"],
                "subcategory": prod["subcategory"],
                "unit": prod["unit"],
                "priorityTier": tier,
                "priorityLabel": tier_label,
                "generationPrompt": build_prompt_text(pinfo),
                "generationStatus": "PENDING_QUOTA_RESET",
                "originalImagePath": None,
                "optimizedImagePath": None,
                "publicImageUrl": svg_rel,
                "visualVerificationStatus": "PENDING_PHOTOREALISTIC_GENERATION",
                "imageDimensions": "400x400 (SVG fallback)",
                "originalBytes": None,
                "optimizedBytes": svg_sz,
                "retryCount": 0,
                "failureReason": "429 RESOURCE_EXHAUSTED / QUOTA_EXHAUSTED (gemini-3.1-flash-image)" if attempted_quota else "Deferred cleanly after 429 hard quota stop",
                "quotaResetTimeStamp": QUOTA_RESET_ISO,
            })
            asset_entries.append({
                "sku": sku,
                "productName": prod["name"],
                "brand": prod["brand"],
                "categorySlug": prod["categorySlug"],
                "imageFilename": f"{sku}.svg",
                "publicPath": svg_rel,
                "imageOrigin": "PHASE7_VECTOR_FALLBACK",
                "generatedOrLicensed": "Programmatic SVG studio illustration retained cleanly pending quota reset",
                "usageRights": "Project-owned SVG asset",
                "dimensions": "400x400",
                "fileSizeBytes": svg_sz,
                "altText": f"{prod['name']} by {prod['brand']}",
                "visualReviewStatus": "PENDING_PHOTOREALISTIC_UPGRADE",
                "limitations": "Awaiting image-generator quota reset (2026-11-26T16:14:24Z).",
            })

    # Write updated authoritative catalogue & manifests
    CATALOGUE_PATH.write_text(json.dumps(catalogue, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    progress_doc = {
        "schemaVersion": "9.2.0-checkpoint",
        "generatedAtUtc": datetime.now(timezone.utc).isoformat(),
        "totalProducts": len(progress_entries),
        "completedPhotorealisticCount": len(verified_skus),
        "remainingPendingCount": len(progress_entries) - len(verified_skus),
        "completedSkus": verified_skus,
        "quotaResetTimeStamp": QUOTA_RESET_ISO,
        "optimizationStats": {
            "rawJpgTotalBytes": raw_total_bytes,
            "optimizedWebpTotalBytes": webp_total_bytes,
            "compressionReductionPct": round((1.0 - (webp_total_bytes / max(raw_total_bytes, 1))) * 100.0, 2),
        },
        "prioritySummary": {
            f"tier_{t}": {
                "total": sum(1 for x in progress_entries if x["priorityTier"] == t),
                "completed": sum(1 for x in progress_entries if x["priorityTier"] == t and x["generationStatus"] == "COMPLETED_VERIFIED"),
                "pending": sum(1 for x in progress_entries if x["priorityTier"] == t and x["generationStatus"] != "COMPLETED_VERIFIED"),
            }
            for t in range(1, 6)
        },
        "items": progress_entries,
    }
    PROGRESS_MANIFEST_PATH.write_text(json.dumps(progress_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    asset_doc = {
        "schemaVersion": "9.2.0-checkpoint",
        "generatedAtUtc": datetime.now(timezone.utc).isoformat(),
        "catalogueCount": len(asset_entries),
        "photorealisticWebpCount": len(verified_skus),
        "svgFallbackCount": len(asset_entries) - len(verified_skus),
        "items": asset_entries,
    }
    ASSET_MANIFEST_PATH.write_text(json.dumps(asset_doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

    print(json.dumps({
        "verified_webp": len(verified_skus),
        "pending_svg": len(progress_entries) - len(verified_skus),
        "raw_total_kb": round(raw_total_bytes / 1024, 1),
        "webp_total_kb": round(webp_total_bytes / 1024, 1),
        "reduction_pct": progress_doc["optimizationStats"]["compressionReductionPct"],
        "prioritySummary": progress_doc["prioritySummary"],
    }, indent=2))


if __name__ == "__main__":
    main()
