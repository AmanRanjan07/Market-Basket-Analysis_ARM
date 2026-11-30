"""Generate high-resolution (1536x1536) commercial packaging label textures for Blender 3D packshots.

Reads exact brand, productName, unit, subcategory, and recommendedPackagingColors
from `data/exports/basketiq_final_51_images.json` and renders crisp, typographically
accurate labels using Windows TrueType fonts and Pillow.
"""

from __future__ import annotations

import json
import math
import random
import re
import textwrap
from pathlib import Path
from typing import Dict, List, Tuple

from PIL import Image, ImageDraw, ImageFilter, ImageFont

WINDOWS_FONTS = Path("C:/Windows/Fonts")


def _load_font(candidates: List[str], size: int) -> ImageFont.FreeTypeFont:
    for name in candidates:
        p = WINDOWS_FONTS / name
        if p.exists():
            return ImageFont.truetype(str(p), size=size)
    return ImageFont.load_default()


def _hex_to_rgb(hex_str: str) -> Tuple[int, int, int]:
    h = hex_str.lstrip("#")
    return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))


def _luminance(rgb: Tuple[int, int, int]) -> float:
    return (0.299 * rgb[0] + 0.587 * rgb[1] + 0.114 * rgb[2]) / 255.0


def _mix(c1: Tuple[int, int, int], c2: Tuple[int, int, int], t: float) -> Tuple[int, int, int]:
    return tuple(int(c1[i] * (1 - t) + c2[i] * t) for i in range(3))


CATEGORY_PALETTES: Dict[str, Tuple[Tuple[int, int, int], Tuple[int, int, int], Tuple[int, int, int]]] = {
    "staples-essentials": ((19, 70, 46), (245, 239, 226), (198, 162, 86)),
    "snacks-packaged-foods": ((184, 42, 34), (255, 246, 224), (245, 178, 38)),
    "dairy-breakfast": ((24, 92, 168), (248, 250, 252), (242, 194, 58)),
    "beverages": ((222, 118, 22), (255, 249, 235), (38, 112, 54)),
    "cooking-oils-spices": ((166, 38, 28), (253, 244, 222), (214, 152, 42)),
    "instant-ready-to-cook": ((204, 78, 24), (255, 248, 236), (48, 122, 62)),
    "household-essentials": ((18, 102, 196), (235, 248, 255), (120, 212, 184)),
    "personal-care": ((42, 118, 92), (244, 248, 242), (186, 156, 104)),
    "bakery-cereals": ((136, 78, 38), (252, 245, 232), (216, 164, 72)),
    "fresh-produce": ((36, 102, 52), (238, 226, 202), (196, 168, 116)),
}


def extract_palette(item: dict) -> Tuple[Tuple[int, int, int], Tuple[int, int, int], Tuple[int, int, int]]:
    """Extract primary, secondary/panel, and accent RGB colors from spec."""
    cat = item.get("categorySlug", "staples-essentials")
    default_pal = CATEGORY_PALETTES.get(cat, ((19, 70, 46), (245, 239, 226), (198, 162, 86)))
    text = item.get("recommendedPackagingColors", "") or ""
    hexes = re.findall(r"#[0-9A-Fa-f]{6}", text)
    if len(hexes) >= 2:
        c1 = _hex_to_rgb(hexes[0])
        c2 = _hex_to_rgb(hexes[1])
        c3 = _hex_to_rgb(hexes[2]) if len(hexes) >= 3 else default_pal[2]
        return c1, c2, c3
    if len(hexes) == 1:
        c1 = _hex_to_rgb(hexes[0])
        return c1, default_pal[1], default_pal[2]
    return default_pal


def classify_shape(item: dict) -> str:
    """Map packagingType description to one of the 3D Blender geometry builders."""
    pt = (item.get("packagingType") or "").lower()
    cat = (item.get("categorySlug") or "").lower()
    if any(k in pt for k in ["handle jug", "toilet cleaner", "angled-neck"]):
        return "bottle_handle"
    if any(k in pt for k in ["pump dispenser", "flip-top bottle", "hourglass pet", "pet soft drink", "bottle"]):
        return "bottle_pet"
    if "squeeze tube" in pt or "tube" in pt:
        return "tube"
    if "tetra pak" in pt or "aseptic" in pt or "cream carton" in pt:
        return "carton_tetrapak"
    if any(k in pt for k in ["glass pantry jar", "jar"]):
        return "jar"
    if any(k in pt for k in ["dahi tub", "yogurt", "cup pot", "cup"]):
        return "cup"
    if any(k in pt for k in ["can", "tin"]):
        return "can"
    if any(k in pt for k in ["cardboard", "caddy box", "carton", "cookie carton", "spice box", "soap carton", "egg pulp"]):
        return "box"
    if any(k in pt for k in ["pouch", "bag", "packet", "sachet", "wrapper", "multi-pack", "twin-pack"]):
        return "pouch"
    if any(k in pt for k in ["tray", "punnet", "cluster", "blister"]):
        return "box"
    if cat == "household-essentials":
        return "bottle_handle"
    return "pouch"


def _draw_centered_wrapped(
    draw: ImageDraw.ImageDraw,
    text: str,
    center_x: int,
    start_y: int,
    max_chars: int,
    font: ImageFont.FreeTypeFont,
    fill: Tuple[int, int, int],
    line_spacing: int = 12,
) -> int:
    lines = textwrap.wrap(text, width=max_chars) or [text]
    y = start_y
    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=font)
        w = bbox[2] - bbox[0]
        h = bbox[3] - bbox[1]
        draw.text((center_x - w // 2, y), line, font=font, fill=fill)
        y += h + line_spacing
    return y


def _draw_grain_window(img: Image.Image, box: Tuple[int, int, int, int], seed: int, tint: Tuple[int, int, int]) -> None:
    """Draw a subtle realistic grain/pulse peek window at the lower panel of pouches."""
    x0, y0, x1, y1 = box
    draw = ImageDraw.Draw(img)
    bg = _mix(tint, (238, 224, 185), 0.72)
    draw.rounded_rectangle(box, radius=28, fill=bg, outline=(198, 162, 86), width=5)
    rng = random.Random(seed)
    for _ in range(420):
        gx = rng.randint(x0 + 12, x1 - 12)
        gy = rng.randint(y0 + 12, y1 - 12)
        rx = rng.randint(4, 9)
        ry = rng.randint(3, 6)
        col = _mix(tint, (245, 222, 140), rng.uniform(0.45, 0.92))
        draw.ellipse((gx - rx, gy - ry, gx + rx, gy + ry), fill=col)


def generate_label_texture(item: dict, out_path: Path) -> Path:
    """Generate a 1536x1536 commercial packaging texture PNG for a SKU."""
    W, H = 1536, 1536
    primary, panel, accent = extract_palette(item)
    shape = classify_shape(item)

    # Ensure readable contrast on primary & panel
    if _luminance(primary) > 0.75 and _luminance(panel) > 0.75:
        primary = (28, 86, 56)

    img = Image.new("RGB", (W, H), primary)
    draw = ImageDraw.Draw(img)

    brand = item.get("brand", "BasketIQ")
    product_name = item.get("productName", "Product")
    unit = item.get("unit", "")
    subcat = item.get("subcategory", item.get("category", ""))

    serif_bold = _load_font(["georgiab.ttf", "timesbd.ttf", "segoeuib.ttf"], 92)
    sans_bold = _load_font(["segoeuib.ttf", "arialbd.ttf"], 78)
    sans_med = _load_font(["segoeui.ttf", "arial.ttf"], 46)
    sans_small = _load_font(["segoeuib.ttf", "arialbd.ttf"], 34)
    unit_font = _load_font(["segoeuib.ttf", "arialbd.ttf"], 56)

    # Subtle vertical gradient shading across packaging body
    for y in range(0, H, 4):
        t = abs((y / H) - 0.45) * 0.22
        col = _mix(primary, (15, 15, 20), t)
        draw.rectangle((0, y, W, y + 4), fill=col)

    # Top decorative gold/accent band
    draw.rectangle((0, 72, W, 92), fill=accent)
    draw.rectangle((0, H - 92, W, H - 72), fill=accent)

    # Central heritage/modern label panel
    margin_x = 180 if shape in ("pouch", "box", "carton_tetrapak") else 220
    panel_box = (margin_x, 180, W - margin_x, H - 180)
    draw.rounded_rectangle(panel_box, radius=48, fill=panel, outline=accent, width=8)

    # Inner hairline border
    inner_box = (margin_x + 24, 204, W - margin_x - 24, H - 204)
    draw.rounded_rectangle(inner_box, radius=36, outline=_mix(accent, panel, 0.35), width=3)

    cx = W // 2
    dark_ink = primary if _luminance(primary) < 0.48 else (22, 34, 44)
    if _luminance(panel) < 0.35:
        dark_ink = (248, 246, 240)

    # Brand wordmark
    y_cursor = _draw_centered_wrapped(draw, brand, cx, 265, 16, serif_bold, dark_ink, line_spacing=8)

    # Divider ornament
    y_cursor += 18
    draw.line((cx - 220, y_cursor, cx + 220, y_cursor), fill=accent, width=4)
    draw.polygon([(cx, y_cursor - 12), (cx + 12, y_cursor), (cx, y_cursor + 12), (cx - 12, y_cursor)], fill=accent)
    y_cursor += 34

    # Subcategory pill badge
    pill_text = subcat.upper()
    pb = draw.textbbox((0, 0), pill_text, font=sans_small)
    pw = (pb[2] - pb[0]) + 56
    ph = (pb[3] - pb[1]) + 24
    draw.rounded_rectangle((cx - pw // 2, y_cursor, cx + pw // 2, y_cursor + ph), radius=24, fill=primary)
    pill_fg = (250, 248, 242) if _luminance(primary) < 0.6 else (20, 28, 36)
    draw.text((cx - (pb[2] - pb[0]) // 2, y_cursor + 8), pill_text, font=sans_small, fill=pill_fg)
    y_cursor += ph + 44

    # Product Name
    y_cursor = _draw_centered_wrapped(draw, product_name, cx, y_cursor, 18, sans_bold, dark_ink, line_spacing=14)

    # Visual motif in lower half of label
    if shape == "pouch" and item.get("categorySlug") in ("staples-essentials", "cooking-oils-spices", "bakery-cereals"):
        _draw_grain_window(img, (margin_x + 90, 930, W - margin_x - 90, 1210), hash(item["sku"]), accent)
    else:
        # Smooth organic wave / studio badge motif
        wave_y = 1020
        draw.ellipse((cx - 170, wave_y - 90, cx + 170, wave_y + 150), fill=_mix(accent, panel, 0.55), outline=accent, width=5)
        tagline = "PURE & AUTHENTIC" if item.get("categorySlug") != "household-essentials" else "ACTIVE FORMULA"
        tb = draw.textbbox((0, 0), tagline, font=sans_small)
        draw.text((cx - (tb[2] - tb[0]) // 2, wave_y + 12), tagline, font=sans_small, fill=dark_ink)

    # Net weight / volume badge at bottom-right of panel
    if unit:
        ub = draw.textbbox((0, 0), unit, font=unit_font)
        uw = (ub[2] - ub[0]) + 52
        uh = (ub[3] - ub[1]) + 28
        ux1 = W - margin_x - 56
        uy1 = H - 220
        draw.rounded_rectangle((ux1 - uw, uy1 - uh, ux1, uy1), radius=20, fill=primary, outline=accent, width=4)
        unit_fg = (250, 248, 242) if _luminance(primary) < 0.6 else (20, 28, 36)
        draw.text((ux1 - uw + 26, uy1 - uh + 10), unit, font=unit_font, fill=unit_fg)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, format="PNG")
    return out_path


if __name__ == "__main__":
    import sys

    skus = sys.argv[1:] or ["BIQ-012", "BIQ-128", "BIQ-080"]
    spec_path = Path("data/exports/basketiq_final_51_images.json")
    data = json.loads(spec_path.read_text(encoding="utf-8"))
    by_sku = {p["sku"]: p for p in data["products"]}
    tex_dir = Path("data/assets_staging/blender_textures")
    for s in skus:
        p = generate_label_texture(by_sku[s], tex_dir / f"{s}.png")
        print(f"Generated texture: {p} (shape={classify_shape(by_sku[s])})")
