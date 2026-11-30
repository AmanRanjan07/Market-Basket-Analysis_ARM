"""Resumable Sequential Batch Renderer for all 51 Pending Storefront SKUs.

1. Generates 2048x2048 packaging textures via blender_texture_gen_v2.py
2. Renders 1024x1024 RGBA Cycles CPU + OpenImageDenoise PNGs via blender_packshot_scene_v2.py
3. Composites RGBA shadow-catcher output onto exact #F7F6F1 warm ivory background
4. Saves resumable progress, render times, peak RAM, and failures after every SKU
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from blender_texture_gen_v2 import extract_palette, generate_texture_v2

BLENDER_EXE = Path(r"C:\Users\91799\tools\blender\blender-4.2.23-windows-x64\blender.exe")
SPEC_PATH = ROOT / "data" / "exports" / "basketiq_final_51_images.json"
TEX_DIR = ROOT / "data" / "assets_staging" / "blender_textures_v2"
RAW_RGBA_DIR = ROOT / "data" / "assets_staging" / "blender_raw_rgba"
FINAL_PNG_DIR = ROOT / "data" / "assets_staging" / "blender_final_png"
PROGRESS_PATH = ROOT / "data" / "manifests" / "blender_batch_progress.json"
SCENE_SCRIPT = ROOT / "scripts" / "blender_packshot_scene_v2.py"

IVORY_BG = (247, 246, 241)


def _rgb_to_hex(rgb):
    return "#{:02X}{:02X}{:02X}".format(*rgb)


def _composite_ivory(rgba_path: Path, out_rgb_path: Path) -> None:
    fg = Image.open(rgba_path).convert("RGBA")
    bg = Image.new("RGBA", fg.size, (*IVORY_BG, 255))
    comp = Image.alpha_composite(bg, fg).convert("RGB")
    out_rgb_path.parent.mkdir(parents=True, exist_ok=True)
    comp.save(out_rgb_path, format="PNG")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--skus", nargs="*", default=None, help="Optional subset of SKUs to render (forces re-render)")
    parser.add_argument("--samples", type=int, default=48)
    parser.add_argument("--res", type=int, default=1024)
    parser.add_argument("--force", action="store_true")
    args = parser.parse_args()

    spec = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
    products = spec["products"]
    if args.skus:
        target_set = set(args.skus)
        products = [p for p in products if p["sku"] in target_set]
        args.force = True

    progress = {}
    if PROGRESS_PATH.exists():
        progress = json.loads(PROGRESS_PATH.read_text(encoding="utf-8"))
    records = progress.get("records", {})

    TEX_DIR.mkdir(parents=True, exist_ok=True)
    RAW_RGBA_DIR.mkdir(parents=True, exist_ok=True)
    FINAL_PNG_DIR.mkdir(parents=True, exist_ok=True)

    batch_t0 = time.perf_counter()
    for idx, item in enumerate(products, start=1):
        sku = item["sku"]
        final_png = FINAL_PNG_DIR / f"{sku}.png"
        if not args.force and records.get(sku, {}).get("status") == "COMPLETED" and final_png.exists():
            print(f"[{idx}/{len(products)}] SKIP {sku} (already completed)")
            continue

        t0 = time.perf_counter()
        try:
            primary, _, accent = extract_palette(item)
            tex_path, shape = generate_texture_v2(item, TEX_DIR / f"{sku}.png")
            rgba_path = RAW_RGBA_DIR / f"{sku}.png"

            proc = subprocess.run(
                [
                    str(BLENDER_EXE),
                    "--background",
                    "--python",
                    str(SCENE_SCRIPT),
                    "--",
                    "--sku",
                    sku,
                    "--shape",
                    shape,
                    "--texture",
                    str(tex_path),
                    "--primary",
                    _rgb_to_hex(primary),
                    "--accent",
                    _rgb_to_hex(accent),
                    "--out",
                    str(rgba_path),
                    "--samples",
                    str(args.samples),
                    "--res",
                    str(args.res),
                ],
                capture_output=True,
                text=True,
                check=True,
            )
            _composite_ivory(rgba_path, final_png)
            elapsed = time.perf_counter() - t0
            peak_matches = re.findall(r"Peak\s+([0-9.]+)M", proc.stdout)
            peak_mb = max((float(x) for x in peak_matches), default=0.0)
            records[sku] = {
                "sku": sku,
                "shape": shape,
                "status": "COMPLETED",
                "elapsed_sec": round(elapsed, 2),
                "peak_mb": round(peak_mb, 1),
                "png_bytes": final_png.stat().st_size,
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }
            print(f"[{idx}/{len(products)}] OK   {sku} ({shape:15s}) | {elapsed:.1f}s | {peak_mb:.1f} MB")
        except Exception as exc:
            elapsed = time.perf_counter() - t0
            records[sku] = {
                "sku": sku,
                "status": "FAILED",
                "error": str(exc)[-400:],
                "elapsed_sec": round(elapsed, 2),
                "updated_at": datetime.now(timezone.utc).isoformat(),
            }
            print(f"[{idx}/{len(products)}] FAIL {sku} | {exc}")

        # Save progress atomically after every SKU
        completed_cnt = sum(1 for r in records.values() if r.get("status") == "COMPLETED")
        failed_cnt = sum(1 for r in records.values() if r.get("status") == "FAILED")
        PROGRESS_PATH.write_text(
            json.dumps(
                {
                    "totalTarget": 51,
                    "completedCount": completed_cnt,
                    "failedCount": failed_cnt,
                    "totalElapsedSec": round(sum(r.get("elapsed_sec", 0.0) for r in records.values()), 2),
                    "records": records,
                },
                indent=2,
            ),
            encoding="utf-8",
        )

    total_wall = time.perf_counter() - batch_t0
    print(f"\nBatch finished in {total_wall:.1f}s | Completed: {sum(1 for r in records.values() if r.get('status')=='COMPLETED')}/51")


if __name__ == "__main__":
    main()
