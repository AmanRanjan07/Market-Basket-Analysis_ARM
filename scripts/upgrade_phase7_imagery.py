#!/usr/bin/env python3
"""
Phase 7 Studio Vector Packshot & Category Aisle Asset Upgrade for BasketIQ.
Preserves `basketiq_catalogue_v1.json` bit-for-bit untouched while upgrading all
180 product SVG illustrations, 10 category illustrations, placeholder.svg, and
`data/manifests/product_asset_manifest.json` with studio packaging gradients,
subcategory-specific silhouettes, zero internal SKU pills, and zero clutter text.
"""

import html
import json
from pathlib import Path
from typing import Dict, Tuple

ROOT = Path(__file__).resolve().parent.parent
CATALOGUE_PATH = ROOT / "backend" / "src" / "main" / "resources" / "catalogue" / "basketiq_catalogue_v1.json"
PROD_IMG_DIR = ROOT / "frontend" / "public" / "images" / "products"
CAT_IMG_DIR = ROOT / "frontend" / "public" / "images" / "categories"
HERO_IMG_PATH = ROOT / "frontend" / "public" / "images" / "hero" / "basketiq-hero-editorial.jpg"
MANIFEST_OUT = ROOT / "data" / "manifests" / "product_asset_manifest.json"

# Flavor / product-specific studio palette overrides based on keywords in product name
KEYWORD_PALETTES = [
    ("turmeric", ("#FFFBEB", "#B45309", "#F59E0B", "#FEF3C7")),
    ("chilli", ("#FEF2F2", "#991B1B", "#DC2626", "#FEE2E2")),
    ("mirch", ("#FEF2F2", "#991B1B", "#DC2626", "#FEE2E2")),
    ("coriander", ("#F7FEE7", "#3F6212", "#65A30D", "#ECFCCB")),
    ("charcoal", ("#F3F4F6", "#111827", "#374151", "#E5E7EB")),
    ("chocolate", ("#FDF8F6", "#4A2511", "#7C2D12", "#F5E6D3")),
    ("cocoa", ("#FDF8F6", "#4A2511", "#7C2D12", "#F5E6D3")),
    ("choco", ("#FDF8F6", "#4A2511", "#7C2D12", "#F5E6D3")),
    ("coffee", ("#FDF8F6", "#432818", "#99582A", "#EDE0D4")),
    ("green tea", ("#F0FDF4", "#166534", "#22C55E", "#DCFCE7")),
    ("mango", ("#FFFBEB", "#C2410C", "#F59E0B", "#FEF3C7")),
    ("orange", ("#FFF7ED", "#C2410C", "#F97316", "#FFEDD5")),
    ("pomegranate", ("#FFF1F2", "#9F1239", "#E11D48", "#FFE4E6")),
    ("lemon", ("#FEFCE8", "#A16207", "#EAB308", "#FEF9C3")),
    ("lavender", ("#FAF5FF", "#6B21A8", "#9333EA", "#F3E8FF")),
    ("sandalwood", ("#FFFBEB", "#92400E", "#D97706", "#FDE68A")),
    ("honey", ("#FFFBEB", "#92400E", "#D97706", "#FEF3C7")),
    ("ghee", ("#FFFBEB", "#92400E", "#F59E0B", "#FEF3C7")),
    ("olive", ("#F7FEE7", "#365314", "#65A30D", "#ECFCCB")),
    ("mustard", ("#FEFCE8", "#854D0E", "#CA8A04", "#FEF9C3")),
    ("tomato", ("#FEF2F2", "#991B1B", "#EF4444", "#FEE2E2")),
    ("apple", ("#FEF2F2", "#991B1B", "#E11D48", "#FFE4E6")),
    ("banana", ("#FEFCE8", "#A16207", "#FACC15", "#FEF9C3")),
    ("onion", ("#FDF2F8", "#831843", "#BE185D", "#FCE7F3")),
    ("potato", ("#FAF5EF", "#78350F", "#B45309", "#FDE68A")),
    ("pink salt", ("#FFF1F2", "#9F1239", "#FB7185", "#FFE4E6")),
    ("brown", ("#FAF5EF", "#5C4033", "#A16207", "#EFE5D8")),
]

CATEGORY_DEFAULTS: Dict[str, Tuple[str, str, str, str]] = {
    "staples-essentials": ("#F8F5EE", "#10271F", "#C2852E", "#EAE2D2"),
    "snacks-packaged-foods": ("#FFF8EB", "#7C2D12", "#EA580C", "#FFEDD5"),
    "dairy-breakfast": ("#F0F6FE", "#1E3A8A", "#2563EB", "#DBEAFE"),
    "beverages": ("#EEFBF3", "#064E3B", "#059669", "#D1FAE5"),
    "cooking-oils-spices": ("#FFF5EE", "#7C2D12", "#D97706", "#FFEDD5"),
    "instant-ready-to-cook": ("#FEF2F2", "#7F1D1D", "#DC2626", "#FEE2E2"),
    "household-essentials": ("#EFFCFA", "#134E4A", "#0D9488", "#CCFBF1"),
    "personal-care": ("#FDF2F8", "#701A75", "#C026D3", "#FAE8FF"),
    "bakery-cereals": ("#FBF7F0", "#5B21B6", "#D97706", "#F3E8FF"),
    "fresh-produce": ("#F2FCF4", "#14532D", "#16A34A", "#DCFCE7"),
}


def pick_palette(prod: dict) -> Tuple[str, str, str, str]:
    lname = prod["name"].lower()
    for kw, pal in KEYWORD_PALETTES:
        if kw in lname:
            return pal
    return CATEGORY_DEFAULTS.get(prod["categorySlug"], ("#F7F7F2", "#10271F", "#1F5E4B", "#E6ECE8"))


def pick_silhouette(prod: dict) -> str:
    slug = prod["categorySlug"]
    sub = (prod.get("subcategory") or "").lower()
    lname = prod["name"].lower()

    if "rice" in sub:
        return "rice_sack"
    if "dal" in sub or "pulses" in sub or "breakfast grains" in sub or "whole spices" in sub:
        return "window_pouch"
    if "flour" in sub or "sweetener" in sub or "salt" in sub:
        return "craft_pouch"
    if "chips" in sub or "popcorn" in sub or "namkeen" in sub or "nuts" in sub or "healthy snacks" in sub:
        return "foil_bag"
    if "chocolate" in sub:
        return "choc_bar"
    if "biscuit" in sub or "cookie" in sub or "cracker" in sub or "traditional" in sub:
        return "biscuit_pack"
    if "milk" in sub or "cream" in sub or "dairy drinks" in sub or "dairy staples" in sub:
        return "bottle" if ("bottle" in lname or "flavoured" in lname) else "carton"
    if "butter" in sub or "cheese" in sub:
        return "dairy_brick"
    if "paneer" in sub or "curd" in sub or "yogurt" in sub:
        return "tub"
    if "eggs" in sub:
        return "egg_tray"
    if "tea" in sub and "bags" not in lname and "iced" not in lname:
        return "tea_tin"
    if "coffee" in sub and "pouch" not in lname and "can" not in lname:
        return "jar"
    if "juice" in sub or "water" in sub:
        return "juice_carton" if "juice" in sub else "bottle"
    if "soft drink" in sub:
        return "can" if "can" in lname else "bottle"
    if "oils" in sub or "coconut hair oil" in lname:
        return "oil_bottle"
    if "ghee" in sub or "spreads" in sub:
        return "jar"
    if "sauce" in sub or "condiment" in sub:
        return "sauce_bottle"
    if "noodle" in sub or "pasta" in sub or "vermicelli" in sub:
        return "noodle_pack"
    if "detergent" in lname and ("liquid" in lname or "conditioner" in lname):
        return "jug"
    if "spray" in lname or "cleaner" in sub or "freshener" in sub:
        return "spray"
    if "oral care" in sub:
        return "tube"
    if "soap" in lname:
        return "soap_box"
    if "shampoo" in lname or "handwash" in lname or "body wash" in lname or "lotion" in lname or "face wash" in lname:
        return "pump_bottle"
    if "bread" in sub or "buns" in sub:
        return "bread_bag"
    if "cereal" in sub or "mixes" in sub or "soup" in sub or "box" in lname:
        return "box"
    if "fresh-produce" in slug:
        return "produce_apple" if "apple" in lname else (
            "produce_banana" if "banana" in lname else (
                "produce_tomato" if "tomato" in lname else (
                    "produce_onion" if "onion" in lname else "produce_potato"
                )
            )
        )
    return "craft_pouch"


def render_studio_packshot(sil: str, primary: str, accent: str, tint: str, brand: str, short_label: str) -> str:
    b_txt = html.escape(brand[:14].upper())
    l_txt = html.escape(short_label[:18])

    def label_plate(x: int, y: int, w: int, h: int) -> str:
        cx = x + w // 2
        return (
            f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="10" fill="#FFFFFF" stroke="{primary}" stroke-width="1.5" opacity="0.96"/>'
            f'<rect x="{x}" y="{y}" width="{w}" height="18" rx="4" fill="{primary}"/>'
            f'<text x="{cx}" y="{y+12}" text-anchor="middle" font-family="Arial, sans-serif" font-size="9" font-weight="800" fill="#FFFFFF" letter-spacing="0.8">{b_txt}</text>'
            f'<circle cx="{cx}" cy="{y+40}" r="14" fill="{tint}"/>'
            f'<circle cx="{cx}" cy="{y+40}" r="6" fill="{accent}"/>'
            f'<text x="{cx}" y="{y+h-12}" text-anchor="middle" font-family="Arial, sans-serif" font-size="11" font-weight="800" fill="#18201B">{l_txt}</text>'
        )

    if sil == "rice_sack":
        return (
            f'<path d="M124 88 Q200 100 276 88 L286 312 Q286 330 264 330 L136 330 Q114 330 114 312 Z" fill="url(#packBody)" stroke="{primary}" stroke-width="3"/>'
            f'<path d="M130 98 L270 98" stroke="{accent}" stroke-width="4" stroke-dasharray="6,4"/>'
            + label_plate(136, 134, 128, 124)
        )
    if sil == "window_pouch":
        return (
            f'<path d="M126 78 L274 78 L284 316 Q284 330 268 330 L132 330 Q116 330 116 316 Z" fill="url(#packBody)" stroke="{primary}" stroke-width="3"/>'
            f'<rect x="132" y="84" width="136" height="22" rx="4" fill="{primary}"/>'
            f'<rect x="148" y="196" width="104" height="92" rx="46" fill="{tint}" stroke="{accent}" stroke-width="2"/>'
            f'<circle cx="176" cy="238" r="10" fill="{accent}" opacity="0.75"/>'
            f'<circle cx="204" cy="252" r="12" fill="{primary}" opacity="0.65"/>'
            f'<circle cx="222" cy="228" r="9" fill="{accent}" opacity="0.85"/>'
            + label_plate(140, 118, 120, 70)
        )
    if sil == "foil_bag":
        return (
            f'<path d="M128 76 L272 76 L264 96 L278 308 L272 328 L128 328 L122 308 L136 96 Z" fill="url(#packAccent)" stroke="{primary}" stroke-width="3" stroke-linejoin="round"/>'
            f'<path d="M128 84 L272 84" stroke="#FFFFFF" stroke-width="2" opacity="0.6"/>'
            f'<path d="M128 318 L272 318" stroke="#FFFFFF" stroke-width="2" opacity="0.6"/>'
            + label_plate(138, 132, 124, 116)
        )
    if sil == "biscuit_pack":
        return (
            f'<rect x="96" y="128" width="208" height="162" rx="18" fill="url(#packAccent)" stroke="{primary}" stroke-width="3"/>'
            f'<rect x="108" y="140" width="184" height="138" rx="12" fill="#FFFFFF" opacity="0.94"/>'
            f'<circle cx="152" cy="242" r="22" fill="{tint}" stroke="{accent}" stroke-width="2"/>'
            f'<circle cx="192" cy="242" r="22" fill="{tint}" stroke="{accent}" stroke-width="2"/>'
            + label_plate(124, 148, 152, 74)
        )
    if sil == "choc_bar":
        return (
            f'<rect x="134" y="68" width="132" height="118" rx="8" fill="#5C3A21" stroke="#3E2513" stroke-width="2.5"/>'
            f'<line x1="178" y1="68" x2="178" y2="186" stroke="#3E2513" stroke-width="2"/>'
            f'<line x1="222" y1="68" x2="222" y2="186" stroke="#3E2513" stroke-width="2"/>'
            f'<line x1="134" y1="126" x2="266" y2="126" stroke="#3E2513" stroke-width="2"/>'
            f'<path d="M128 158 L272 138 L272 328 L128 328 Z" fill="url(#packAccent)" stroke="{primary}" stroke-width="3"/>'
            + label_plate(140, 182, 120, 112)
        )
    if sil == "carton" or sil == "juice_carton":
        return (
            f'<path d="M142 114 L200 72 L258 114 L258 326 L142 326 Z" fill="url(#packBody)" stroke="{primary}" stroke-width="3" stroke-linejoin="round"/>'
            f'<path d="M142 114 L258 114" stroke="{primary}" stroke-width="3"/>'
            f'<circle cx="232" cy="96" r="10" fill="{accent}" stroke="{primary}" stroke-width="2"/>'
            + label_plate(148, 138, 104, 142)
        )
    if sil == "dairy_brick":
        return (
            f'<rect x="104" y="146" width="192" height="148" rx="14" fill="url(#packBody)" stroke="{primary}" stroke-width="3"/>'
            f'<rect x="104" y="146" width="192" height="28" rx="8" fill="{accent}" opacity="0.25"/>'
            + label_plate(122, 168, 156, 104)
        )
    if sil == "tub":
        return (
            f'<ellipse cx="200" cy="138" rx="92" ry="18" fill="{primary}"/>'
            f'<path d="M114 142 L286 142 L268 318 Q200 336 132 318 Z" fill="url(#packBody)" stroke="{primary}" stroke-width="3"/>'
            + label_plate(136, 174, 128, 102)
        )
    if sil == "egg_tray":
        return (
            f'<rect x="96" y="160" width="208" height="142" rx="18" fill="#E7D8C3" stroke="#785A3C" stroke-width="3"/>'
            f'<ellipse cx="145" cy="184" rx="22" ry="28" fill="#B47244" stroke="#785A3C" stroke-width="2"/>'
            f'<ellipse cx="200" cy="184" rx="22" ry="28" fill="#C48252" stroke="#785A3C" stroke-width="2"/>'
            f'<ellipse cx="255" cy="184" rx="22" ry="28" fill="#B47244" stroke="#785A3C" stroke-width="2"/>'
            + label_plate(118, 206, 164, 78)
        )
    if sil == "tea_tin":
        return (
            f'<rect x="128" y="96" width="144" height="22" rx="8" fill="{accent}" stroke="{primary}" stroke-width="2.5"/>'
            f'<rect x="132" y="118" width="136" height="208" rx="14" fill="url(#packAccent)" stroke="{primary}" stroke-width="3"/>'
            + label_plate(144, 152, 112, 134)
        )
    if sil == "jar":
        return (
            f'<rect x="144" y="80" width="112" height="30" rx="8" fill="{accent}" stroke="{primary}" stroke-width="2.5"/>'
            f'<rect x="126" y="110" width="148" height="218" rx="28" fill="url(#packBody)" stroke="{primary}" stroke-width="3"/>'
            + label_plate(140, 146, 120, 136)
        )
    if sil == "oil_bottle" or sil == "bottle" or sil == "sauce_bottle":
        return (
            f'<rect x="178" y="64" width="44" height="28" rx="6" fill="{accent}" stroke="{primary}" stroke-width="2.5"/>'
            f'<path d="M174 92 L226 92 L252 146 L252 316 Q252 330 236 330 L164 330 Q148 330 148 316 L148 146 Z" fill="url(#packBody)" stroke="{primary}" stroke-width="3"/>'
            + label_plate(158, 166, 84, 124)
        )
    if sil == "can":
        return (
            f'<rect x="148" y="98" width="104" height="226" rx="18" fill="url(#packAccent)" stroke="{primary}" stroke-width="3"/>'
            f'<ellipse cx="200" cy="102" rx="48" ry="8" fill="#E5E7EB" stroke="{primary}" stroke-width="2"/>'
            + label_plate(156, 148, 88, 130)
        )
    if sil == "jug":
        return (
            f'<rect x="158" y="68" width="46" height="28" rx="6" fill="{accent}" stroke="{primary}" stroke-width="2.5"/>'
            f'<path d="M140 96 L248 96 Q272 96 272 132 L272 312 Q272 330 252 330 L140 330 Q122 330 122 312 L122 126 Z" fill="url(#packAccent)" stroke="{primary}" stroke-width="3"/>'
            f'<rect x="226" y="128" width="26" height="78" rx="12" fill="#FAFAF5" stroke="{primary}" stroke-width="2.5"/>'
            + label_plate(134, 152, 84, 134)
        )
    if sil == "spray":
        return (
            f'<path d="M168 72 L240 72 L240 94 L208 94 L208 118 L184 118 L184 94 L168 94 Z" fill="{primary}"/>'
            f'<path d="M164 118 L228 118 L248 188 L248 318 Q248 330 232 330 L160 330 Q144 330 144 318 L144 188 Z" fill="url(#packBody)" stroke="{primary}" stroke-width="3"/>'
            + label_plate(154, 178, 84, 114)
        )
    if sil == "pump_bottle":
        return (
            f'<path d="M188 64 L236 64 L236 78 L206 78 L206 108 L194 108 Z" fill="{primary}"/>'
            f'<rect x="146" y="108" width="108" height="220" rx="22" fill="url(#packBody)" stroke="{primary}" stroke-width="3"/>'
            + label_plate(158, 154, 84, 130)
        )
    if sil == "tube":
        return (
            f'<path d="M144 82 L256 82 L236 286 L164 286 Z" fill="url(#packBody)" stroke="{primary}" stroke-width="3" stroke-linejoin="round"/>'
            f'<rect x="174" y="286" width="52" height="36" rx="6" fill="{primary}"/>'
            + label_plate(160, 128, 80, 118)
        )
    if sil == "soap_box":
        return (
            f'<rect x="104" y="138" width="192" height="162" rx="24" fill="url(#packAccent)" stroke="{primary}" stroke-width="3"/>'
            + label_plate(124, 164, 152, 108)
        )
    if sil == "bread_bag":
        return (
            f'<path d="M132 108 Q200 72 268 108 L268 320 Q268 332 252 332 L148 332 Q132 332 132 320 Z" fill="#FDE68A" stroke="#92400E" stroke-width="3"/>'
            f'<rect x="178" y="82" width="44" height="16" rx="6" fill="{primary}"/>'
            + label_plate(144, 156, 112, 124)
        )
    if sil == "noodle_pack":
        return (
            f'<rect x="108" y="114" width="184" height="196" rx="16" fill="url(#packAccent)" stroke="{primary}" stroke-width="3"/>'
            f'<path d="M128 274 Q164 256 200 274 T272 274" fill="none" stroke="#FFFFFF" stroke-width="4" opacity="0.8"/>'
            + label_plate(126, 134, 148, 116)
        )
    if sil == "produce_apple":
        return (
            f'<circle cx="176" cy="216" r="64" fill="#DC2626" stroke="#7F1D1D" stroke-width="3"/>'
            f'<circle cx="228" cy="222" r="56" fill="#EF4444" stroke="#7F1D1D" stroke-width="3"/>'
            f'<path d="M180 154 Q202 124 224 134 Q202 162 180 154 Z" fill="#16A34A"/>'
        )
    if sil == "produce_banana":
        return (
            f'<path d="M116 250 Q190 296 286 186 Q254 176 238 144 Q212 224 128 228 Z" fill="#FACC15" stroke="#854D0E" stroke-width="3" stroke-linejoin="round"/>'
            f'<path d="M132 268 Q206 314 294 214" fill="none" stroke="#CA8A04" stroke-width="8" stroke-linecap="round"/>'
        )
    if sil == "produce_tomato":
        return (
            f'<circle cx="172" cy="222" r="62" fill="#EF4444" stroke="#991B1B" stroke-width="3"/>'
            f'<circle cx="234" cy="228" r="52" fill="#DC2626" stroke="#991B1B" stroke-width="3"/>'
            f'<path d="M162 160 L172 174 L184 160 L176 148 Z" fill="#15803D"/>'
        )
    if sil == "produce_onion":
        return (
            f'<ellipse cx="182" cy="226" rx="60" ry="54" fill="#A21CAF" stroke="#581C87" stroke-width="3"/>'
            f'<ellipse cx="232" cy="232" rx="48" ry="44" fill="#C026D3" stroke="#581C87" stroke-width="3"/>'
        )
    if sil == "produce_potato":
        return (
            f'<ellipse cx="178" cy="224" rx="68" ry="48" fill="#C29B61" stroke="#78502A" stroke-width="3"/>'
            f'<ellipse cx="232" cy="232" rx="52" ry="38" fill="#D4B07A" stroke="#78502A" stroke-width="3"/>'
        )
    # craft_pouch / box default
    return (
        f'<rect x="122" y="88" width="156" height="238" rx="14" fill="url(#packBody)" stroke="{primary}" stroke-width="3"/>'
        f'<rect x="122" y="88" width="156" height="26" rx="8" fill="{primary}"/>'
        + label_plate(136, 140, 128, 144)
    )


def build_product_svg(prod: dict) -> str:
    bg, primary, accent, tint = pick_palette(prod)
    sil = pick_silhouette(prod)
    raw_name = prod["name"].split(" — ")[0]
    short_title = raw_name[:22] + ("…" if len(raw_name) > 22 else "")
    body_svg = render_studio_packshot(sil, primary, accent, tint, prod.get("brand", "BasketIQ"), short_title)

    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="400" height="400" viewBox="0 0 400 400" role="img" aria-label="{html.escape(prod['name'])}">
  <defs>
    <radialGradient id="stageBg" cx="50%" cy="42%" r="65%">
      <stop offset="0%" stop-color="#FFFFFF"/>
      <stop offset="100%" stop-color="{bg}"/>
    </radialGradient>
    <linearGradient id="packBody" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#FFFFFF"/>
      <stop offset="100%" stop-color="{tint}"/>
    </linearGradient>
    <linearGradient id="packAccent" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{accent}"/>
      <stop offset="100%" stop-color="{primary}"/>
    </linearGradient>
  </defs>
  <rect width="400" height="400" fill="url(#stageBg)"/>
  <ellipse cx="200" cy="336" rx="108" ry="15" fill="{primary}" opacity="0.14"/>
  {body_svg}
</svg>
"""


def build_category_svg(cat: dict) -> str:
    slug = cat["slug"]
    bg, primary, accent, tint = CATEGORY_DEFAULTS.get(slug, ("#FAFAF5", "#10271F", "#1F5E4B", "#DCECE4"))
    sil_map = {
        "staples-essentials": "rice_sack",
        "snacks-packaged-foods": "foil_bag",
        "dairy-breakfast": "carton",
        "beverages": "tea_tin",
        "cooking-oils-spices": "jar",
        "instant-ready-to-cook": "noodle_pack",
        "household-essentials": "jug",
        "personal-care": "pump_bottle",
        "bakery-cereals": "bread_bag",
        "fresh-produce": "produce_apple",
    }
    sil = sil_map.get(slug, "craft_pouch")
    shape = render_studio_packshot(sil, primary, accent, tint, "BasketIQ", cat["name"].split("&")[0].strip())
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="400" height="400" viewBox="0 0 400 400" role="img" aria-label="{html.escape(cat['name'])}">
  <defs>
    <radialGradient id="stageBg" cx="50%" cy="42%" r="65%">
      <stop offset="0%" stop-color="#FFFFFF"/>
      <stop offset="100%" stop-color="{bg}"/>
    </radialGradient>
    <linearGradient id="packBody" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="#FFFFFF"/>
      <stop offset="100%" stop-color="{tint}"/>
    </linearGradient>
    <linearGradient id="packAccent" x1="0%" y1="0%" x2="100%" y2="100%">
      <stop offset="0%" stop-color="{accent}"/>
      <stop offset="100%" stop-color="{primary}"/>
    </linearGradient>
  </defs>
  <rect width="400" height="400" fill="url(#stageBg)"/>
  <ellipse cx="200" cy="336" rx="108" ry="15" fill="{primary}" opacity="0.16"/>
  {shape}
</svg>
"""


def main():
    catalogue = json.loads(CATALOGUE_PATH.read_text(encoding="utf-8"))
    categories = catalogue["categories"]
    products = catalogue["products"]

    PROD_IMG_DIR.mkdir(parents=True, exist_ok=True)
    CAT_IMG_DIR.mkdir(parents=True, exist_ok=True)
    MANIFEST_OUT.parent.mkdir(parents=True, exist_ok=True)

    manifest_assets = []
    for cat in categories:
        slug = cat["slug"]
        cat_file = CAT_IMG_DIR / f"{slug}.svg"
        cat_file.write_text(build_category_svg(cat), encoding="utf-8")
        manifest_assets.append({
            "sku": f"CAT-{slug}",
            "imagePath": f"/images/categories/{slug}.svg",
            "assetType": "category_illustration_svg",
            "imageSource": "BasketIQ Phase 7 Studio Vector Illustration (generated)",
            "licenseStatus": "Project-owned original SVG asset",
            "dimensions": "400x400",
            "fileSizeBytes": cat_file.stat().st_size,
            "altText": cat["name"],
            "knownLimitations": "Clean flat/gradient vector packaging icon; non-photographic representation",
        })

    for prod in products:
        sku = prod["sku"]
        img_file = PROD_IMG_DIR / f"{sku}.svg"
        img_file.write_text(build_product_svg(prod), encoding="utf-8")
        manifest_assets.append({
            "sku": sku,
            "imagePath": f"/images/products/{sku}.svg",
            "assetType": "product_packshot_svg",
            "imageSource": "BasketIQ Phase 7 Studio Vector Packshot (generated)",
            "licenseStatus": "Project-owned original SVG asset",
            "dimensions": "400x400",
            "fileSizeBytes": img_file.stat().st_size,
            "altText": prod["name"],
            "knownLimitations": "Stylized vector packshot rather than studio product photography; avoids third-party copyright claims",
        })

    if HERO_IMG_PATH.exists():
        manifest_assets.append({
            "sku": "HERO-EDITORIAL",
            "imagePath": "/images/hero/basketiq-hero-editorial.jpg",
            "assetType": "hero_editorial_raster",
            "imageSource": "Project-generated AI editorial studio composition (local static asset)",
            "licenseStatus": "Project-owned generated editorial illustration",
            "dimensions": "1200x896",
            "fileSizeBytes": HERO_IMG_PATH.stat().st_size,
            "altText": "BasketIQ curated Indian supermarket staples and packaged groceries in forest-green basket",
            "knownLimitations": "Illustrative composite scene; unbranded generic packaging",
        })

    manifest_doc = {
        "version": "2.0.0",
        "assetCount": len(manifest_assets),
        "productsCount": len(products),
        "categoriesCount": len(categories),
        "assets": manifest_assets,
    }
    MANIFEST_OUT.write_text(json.dumps(manifest_doc, indent=2), encoding="utf-8")
    print(f"Upgraded {len(categories)} categories + {len(products)} products SVGs; manifest total: {len(manifest_assets)}")


if __name__ == "__main__":
    main()
