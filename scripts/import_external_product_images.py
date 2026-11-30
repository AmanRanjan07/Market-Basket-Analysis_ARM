#!/usr/bin/env python3
"""
BasketIQ Phase 9.2 — External Product Image Importer
Imports externally generated product images (e.g. from ChatGPT) into BasketIQ:
  1. Matches filenames (<SKU>.png / .jpg / .jpeg / .webp, case-insensitive) to SKUs.
  2. Archives raw source images to data/assets_staging/raw_packshots/<SKU>.<ext>.
  3. Converts & optimizes to WebP (1024x1024 max, quality=84, method=6) under
     frontend/public/images/products/<SKU>.webp.
  4. Preserves all original SVG backups under frontend/public/images/products_svg_backup/.
  5. Updates:
     - backend/src/main/resources/catalogue/basketiq_catalogue_v1.json
     - data/manifests/product_imagery_progress_manifest.json
     - data/manifests/product_asset_manifest.json
  6. Refreshes offline catalogue snapshots (data/offline_demo & frontend/public/offline_demo).
  7. Optionally triggers database image-reference sync if backend is running and
     BASKETIQ_ADMIN_EMAIL / BASKETIQ_ADMIN_PASSWORD env vars are provided.

Usage:
    ai-service/.venv/Scripts/python.exe scripts/import_external_product_images.py
    ai-service/.venv/Scripts/python.exe scripts/import_external_product_images.py --input-dir path/to/images --dry-run
    ai-service/.venv/Scripts/python.exe scripts/import_external_product_images.py --input-dir path/to/images --overwrite
"""

import argparse
import json
import os
import pathlib
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.request
from datetime import datetime, timezone

from PIL import Image

ROOT = pathlib.Path(__file__).resolve().parent.parent
DEFAULT_INPUT_DIR = ROOT / "data" / "assets_staging" / "external_imports"
RAW_ARCHIVE_DIR = ROOT / "data" / "assets_staging" / "raw_packshots"
PUBLIC_PRODUCTS_DIR = ROOT / "frontend" / "public" / "images" / "products"
SVG_BACKUP_DIR = ROOT / "frontend" / "public" / "images" / "products_svg_backup"

PROGRESS_MANIFEST_PATH = ROOT / "data" / "manifests" / "product_imagery_progress_manifest.json"
ASSET_MANIFEST_PATH = ROOT / "data" / "manifests" / "product_asset_manifest.json"
CATALOGUE_PATH = ROOT / "backend" / "src" / "main" / "resources" / "catalogue" / "basketiq_catalogue_v1.json"

SUPPORTED_EXTS = {".png", ".jpg", ".jpeg", ".webp"}
SKU_PATTERN = re.compile(r"(BIQ[-_]\d{3})", re.IGNORECASE)


def normalize_sku(filename_stem: str) -> str | None:
    m = SKU_PATTERN.search(filename_stem)
    if not m:
        return None
    return m.group(1).upper().replace("_", "-")


def refresh_offline_catalogue_snapshots(catalogue: dict) -> None:
    """Update catalogue_page0.json and catalogue_page1.json imageUrl fields offline-safe."""
    by_sku = {p["sku"]: p["imageUrl"] for p in catalogue.get("products", [])}
    for folder in (ROOT / "data" / "offline_demo", ROOT / "frontend" / "public" / "offline_demo"):
        for fname in ("catalogue_page0.json", "catalogue_page1.json"):
            fpath = folder / fname
            if not fpath.exists():
                continue
            doc = json.loads(fpath.read_text(encoding="utf-8"))
            content = doc.get("data", {}).get("content", [])
            updated = 0
            for item in content:
                sku = item.get("sku")
                if sku in by_sku and item.get("imageUrl") != by_sku[sku]:
                    item["imageUrl"] = by_sku[sku]
                    updated += 1
            if updated:
                fpath.write_text(json.dumps(doc, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
                print(f"  [SYNC] Updated {updated} imageUrl(s) in {fpath.relative_to(ROOT)}")


def sync_live_database_if_configured() -> None:
    """If backend is up and admin credentials are provided via env, trigger idempotent seed sync."""
    backend_url = os.getenv("BASKETIQ_BACKEND_URL", "http://localhost:8081").rstrip("/")
    email = os.getenv("BASKETIQ_ADMIN_EMAIL", "").strip()
    password = os.getenv("BASKETIQ_ADMIN_PASSWORD", "").strip()
    if not email or not password:
        print("  [DB]   Live DB sync skipped (set BASKETIQ_ADMIN_EMAIL & BASKETIQ_ADMIN_PASSWORD env vars to trigger /api/admin/catalogue/seed, or restart backend with seed-on-startup=true).")
        return

    try:
        login_req = urllib.request.Request(
            f"{backend_url}/api/auth/login",
            data=json.dumps({"email": email, "password": password}).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(login_req, timeout=10) as resp:
            token = json.loads(resp.read()).get("data", {}).get("token")
        if not token:
            print("  [DB]   Could not obtain admin JWT; skipping live DB sync.")
            return

        seed_req = urllib.request.Request(
            f"{backend_url}/api/admin/catalogue/seed",
            data=b"{}",
            headers={"Content-Type": "application/json", "Authorization": f"Bearer {token}"},
            method="POST",
        )
        with urllib.request.urlopen(seed_req, timeout=20) as resp:
            res = json.loads(resp.read())
            print(f"  [DB]   Live DB catalogue image sync complete: {res.get('data')}")
    except Exception as exc:
        print(f"  [DB]   Live DB sync skipped ({exc}). Restart backend with seed-on-startup=true to apply.")


def main() -> int:
    parser = argparse.ArgumentParser(description="Import external product packshots into BasketIQ.")
    parser.add_argument("--input-dir", type=pathlib.Path, default=DEFAULT_INPUT_DIR, help="Folder containing <SKU>.png/.jpg/.webp images")
    parser.add_argument("--overwrite", action="store_true", help="Overwrite already COMPLETED_VERIFIED SKUs")
    parser.add_argument("--dry-run", action="store_true", help="Preview matches without modifying files")
    args = parser.parse_args()

    args.input_dir.mkdir(parents=True, exist_ok=True)
    RAW_ARCHIVE_DIR.mkdir(parents=True, exist_ok=True)
    PUBLIC_PRODUCTS_DIR.mkdir(parents=True, exist_ok=True)

    # Verify SVG backups exist
    svg_backups = list(SVG_BACKUP_DIR.glob("BIQ-*.svg")) if SVG_BACKUP_DIR.exists() else []
    print(f"\nBasketIQ External Image Importer")
    print("=" * 55)
    print(f"  Input directory : {args.input_dir}")
    print(f"  SVG backups     : {len(svg_backups)} files preserved")

    manifest = json.loads(PROGRESS_MANIFEST_PATH.read_text(encoding="utf-8"))
    catalogue = json.loads(CATALOGUE_PATH.read_text(encoding="utf-8"))
    asset_manifest = json.loads(ASSET_MANIFEST_PATH.read_text(encoding="utf-8"))

    by_prog = {x["sku"]: x for x in manifest["items"]}
    by_cat = {x["sku"]: x for x in catalogue["products"]}
    by_asset = {x["sku"]: x for x in asset_manifest["items"]}

    candidates = sorted(
        p for p in args.input_dir.iterdir()
        if p.is_file() and p.suffix.lower() in SUPPORTED_EXTS
    )
    if not candidates:
        print(f"  [INFO] No image files found in {args.input_dir}. Place <SKU>.png/.jpg/.webp files there and re-run.")
        return 0

    imported = []
    skipped = []
    unmatched = []

    for src in candidates:
        sku = normalize_sku(src.stem)
        if not sku or sku not in by_prog:
            unmatched.append(src.name)
            continue

        entry = by_prog[sku]
        if entry["generationStatus"] == "COMPLETED_VERIFIED" and not args.overwrite:
            skipped.append(sku)
            continue

        if args.dry_run:
            print(f"  [DRY]  {src.name} -> {sku}.webp")
            imported.append(sku)
            continue

        with Image.open(src) as im:
            rgb = im.convert("RGB")
            if rgb.width > 1024 or rgb.height > 1024:
                rgb.thumbnail((1024, 1024), Image.Resampling.LANCZOS)
            archived = RAW_ARCHIVE_DIR / f"{sku}{src.suffix.lower()}"
            shutil.copy2(src, archived)
            webp_path = PUBLIC_PRODUCTS_DIR / f"{sku}.webp"
            rgb.save(webp_path, format="WEBP", quality=84, method=6)
            w, h = rgb.size

        raw_sz = archived.stat().st_size
        webp_sz = webp_path.stat().st_size

        entry["generationStatus"] = "COMPLETED_VERIFIED"
        entry["originalImagePath"] = f"data/assets_staging/raw_packshots/{archived.name}"
        entry["optimizedImagePath"] = f"frontend/public/images/products/{sku}.webp"
        entry["publicImageUrl"] = f"/images/products/{sku}.webp"
        entry["visualVerificationStatus"] = "EXTERNAL_IMPORT_VERIFIED"
        entry["imageDimensions"] = f"{w}x{h}"
        entry["originalBytes"] = raw_sz
        entry["optimizedBytes"] = webp_sz
        entry["failureReason"] = None
        entry["quotaResetTimeStamp"] = None

        by_cat[sku]["imageUrl"] = f"/images/products/{sku}.webp"
        a = by_asset[sku]
        a["imageFilename"] = f"{sku}.webp"
        a["publicPath"] = f"/images/products/{sku}.webp"
        a["imageOrigin"] = "EXTERNAL_IMPORTED_PACKSHOT"
        a["dimensions"] = f"{w}x{h}"
        a["fileSizeBytes"] = webp_sz
        a["visualReviewStatus"] = "APPROVED"

        imported.append(sku)
        print(f"  [OK]   {src.name} -> {sku}.webp ({w}x{h}, {webp_sz} B)")

    if not args.dry_run and imported:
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

        refresh_offline_catalogue_snapshots(catalogue)
        sync_live_database_if_configured()

    print(f"\n  Summary: imported={len(imported)}, skipped={len(skipped)}, unmatched={len(unmatched)}")
    if unmatched:
        print(f"  Unmatched files: {unmatched}")
    print(f"  Total completed WebP: {manifest['completedPhotorealisticCount']}/180 (remaining: {manifest['remainingPendingCount']})\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
