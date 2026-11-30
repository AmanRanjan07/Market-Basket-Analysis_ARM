"""Sequential Blender Cycles CPU packshot orchestrator for BasketIQ.

Generates high-res PIL packaging textures and invokes Blender 4.2 LTS headless
one SKU at a time, reporting wall-clock render time and peak memory usage.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from blender_texture_gen import classify_shape, extract_palette, generate_label_texture

BLENDER_EXE = Path(r"C:\Users\91799\tools\blender\blender-4.2.23-windows-x64\blender.exe")
SPEC_PATH = ROOT / "data" / "exports" / "basketiq_final_51_images.json"
TEX_DIR = ROOT / "data" / "assets_staging" / "blender_textures"
SCENE_SCRIPT = ROOT / "scripts" / "blender_packshot_scene.py"


def _rgb_to_hex(rgb):
    return "#{:02X}{:02X}{:02X}".format(*rgb)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--skus", nargs="+", default=["BIQ-012", "BIQ-128", "BIQ-080"])
    parser.add_argument("--out-dir", default="data/assets_staging/blender_samples")
    parser.add_argument("--samples", type=int, default=96)
    parser.add_argument("--res", type=int, default=1024)
    args = parser.parse_args()

    if not BLENDER_EXE.exists():
        raise FileNotFoundError(f"Blender executable not found at {BLENDER_EXE}")

    data = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
    by_sku = {p["sku"]: p for p in data["products"]}
    out_dir = ROOT / args.out_dir
    out_dir.mkdir(parents=True, exist_ok=True)
    TEX_DIR.mkdir(parents=True, exist_ok=True)

    results = []
    for sku in args.skus:
        item = by_sku[sku]
        shape = classify_shape(item)
        primary, _, accent = extract_palette(item)
        tex_path = generate_label_texture(item, TEX_DIR / f"{sku}.png")
        out_png = out_dir / f"{sku}.png"

        t0 = time.perf_counter()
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
                str(out_png),
                "--samples",
                str(args.samples),
                "--res",
                str(args.res),
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        elapsed = time.perf_counter() - t0
        peak_matches = re.findall(r"Peak\s+([0-9.]+)M", proc.stdout)
        cycles_peak_mb = max((float(x) for x in peak_matches), default=0.0)
        size_kb = out_png.stat().st_size / 1024.0 if out_png.exists() else 0.0
        print(
            f"[OK] {sku} ({shape:15s}) -> {out_png.relative_to(ROOT)} | "
            f"{size_kb:.1f} KB | {elapsed:.2f}s | Blender Peak RAM: {cycles_peak_mb:.1f} MB"
        )
        results.append(
            {
                "sku": sku,
                "shape": shape,
                "out": str(out_png.relative_to(ROOT)),
                "size_kb": round(size_kb, 1),
                "elapsed_sec": round(elapsed, 2),
                "cycles_peak_mb": round(cycles_peak_mb, 1),
            }
        )

    summary_path = out_dir / "render_metrics.json"
    summary_path.write_text(json.dumps(results, indent=2), encoding="utf-8")
    print(f"Summary saved: {summary_path}")


if __name__ == "__main__":
    main()
