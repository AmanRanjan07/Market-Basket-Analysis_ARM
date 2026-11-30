"""V2 Sequential Blender Sample Renderer + Side-by-Side Comparison Sheet Builder."""

from __future__ import annotations

import json
import re
import subprocess
import sys
import time
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

from blender_texture_gen_v2 import generate_texture_v2

BLENDER_EXE = Path(r"C:\Users\91799\tools\blender\blender-4.2.23-windows-x64\blender.exe")
SPEC_PATH = ROOT / "data" / "exports" / "basketiq_final_51_images.json"
TEX_DIR = ROOT / "data" / "assets_staging" / "blender_textures_v2"
V1_DIR = ROOT / "data" / "assets_staging" / "blender_samples"
V2_DIR = ROOT / "data" / "assets_staging" / "blender_samples_v2"
SCENE_V2 = ROOT / "scripts" / "blender_packshot_scene_v2.py"

SAMPLES_INFO = {
    "BIQ-012": ("#13462E", "#CCA64E", "frontend/public/images/products/BIQ-001.webp"),
    "BIQ-128": ("#1256B8", "#90E6D8", "frontend/public/images/products/BIQ-127.webp"),
    "BIQ-080": ("#EA6A12", "#1A6C2E", "frontend/public/images/products/BIQ-076.webp"),
}


def main():
    data = json.loads(SPEC_PATH.read_text(encoding="utf-8"))
    by_sku = {p["sku"]: p for p in data["products"]}
    V2_DIR.mkdir(parents=True, exist_ok=True)
    TEX_DIR.mkdir(parents=True, exist_ok=True)

    metrics = []
    for sku, (primary, accent, _) in SAMPLES_INFO.items():
        item = by_sku[sku]
        tex_path, shape = generate_texture_v2(item, TEX_DIR / f"{sku}.png")
        out_png = V2_DIR / f"{sku}.png"

        t0 = time.perf_counter()
        proc = subprocess.run(
            [
                str(BLENDER_EXE),
                "--background",
                "--python",
                str(SCENE_V2),
                "--",
                "--sku",
                sku,
                "--shape",
                shape,
                "--texture",
                str(tex_path),
                "--primary",
                primary,
                "--accent",
                accent,
                "--out",
                str(out_png),
                "--samples",
                "64",
                "--res",
                "1024",
            ],
            capture_output=True,
            text=True,
            check=True,
        )
        elapsed = time.perf_counter() - t0
        peak_matches = re.findall(r"Peak\s+([0-9.]+)M", proc.stdout)
        peak_mb = max((float(x) for x in peak_matches), default=0.0)
        size_kb = out_png.stat().st_size / 1024.0
        print(f"[OK] {sku} ({shape}) -> {out_png.relative_to(ROOT)} | {size_kb:.1f} KB | {elapsed:.2f}s | Peak RAM: {peak_mb:.1f} MB")
        metrics.append({"sku": sku, "shape": shape, "size_kb": round(size_kb, 1), "elapsed_sec": round(elapsed, 2), "peak_mb": round(peak_mb, 1)})

    (V2_DIR / "render_metrics_v2.json").write_text(json.dumps(metrics, indent=2), encoding="utf-8")

    # Build 3-row x 3-col side-by-side comparison contact sheet:
    # Col 1: V1 Blender | Col 2: V2 Blender | Col 3: Closest BasketIQ Reference
    cell = 512
    pad = 24
    hdr = 52
    sheet_w = pad * 4 + cell * 3
    sheet_h = hdr + (pad + cell + 36) * 3 + pad
    sheet = Image.new("RGB", (sheet_w, sheet_h), (247, 246, 241))
    draw = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("C:/Windows/Fonts/segoeuib.ttf", 22)
    except Exception:
        font = ImageFont.load_default()

    headers = ["Original Blender (V1)", "Improved Blender (V2)", "BasketIQ Reference Photo"]
    for c_idx, title in enumerate(headers):
        x = pad + c_idx * (cell + pad)
        draw.text((x + 12, 16), title, font=font, fill=(24, 34, 44))

    for r_idx, (sku, (_, _, ref_rel)) in enumerate(SAMPLES_INFO.items()):
        y = hdr + pad + r_idx * (cell + 36 + pad)
        paths = [V1_DIR / f"{sku}.png", V2_DIR / f"{sku}.png", ROOT / ref_rel]
        labels = [f"{sku} (V1)", f"{sku} (V2)", f"Ref: {Path(ref_rel).stem}"]
        for c_idx, (p, lbl) in enumerate(zip(paths, labels)):
            x = pad + c_idx * (cell + pad)
            im = Image.open(p).convert("RGB").resize((cell, cell), Image.Resampling.LANCZOS)
            sheet.paste(im, (x, y))
            draw.rectangle((x, y, x + cell, y + cell), outline=(210, 206, 196), width=2)
            draw.text((x + 8, y + cell + 6), lbl, font=font, fill=(40, 48, 56))

    comp_path = V2_DIR / "comparison_v1_vs_v2_vs_ref.png"
    sheet.save(comp_path, format="PNG")
    print(f"Comparison contact sheet saved: {comp_path}")


if __name__ == "__main__":
    main()
