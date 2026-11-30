# BasketIQ — Product & Category Asset Manifest (`v2.0.0`, Phase 7)

**Generator Script:** [upgrade_phase7_imagery.py](file:///c:/Users/91799/Desktop/mba1/scripts/upgrade_phase7_imagery.py)  
**Machine-Readable Manifest:** [product_asset_manifest.json](file:///c:/Users/91799/Desktop/mba1/data/manifests/product_asset_manifest.json)

## 1. Asset Inventory Summary (`191` Manifested Assets)
| Asset Group | Location | Count | Format & Size | Provenance & Notes |
|---|---|---|---|---|
| **Hero Editorial Studio Scene** | `frontend/public/images/hero/basketiq-hero-editorial.jpg` | `1` | JPEG (`1200x896`, `177.2 KB`) | Project-owned generated editorial illustration depicting packaged Indian groceries in a forest-green basket |
| **Product Studio Packshots** | `frontend/public/images/products/BIQ-001.svg`..`BIQ-180.svg` | `180` | SVG (`400x400`, `191` SVGs total `319.0 KB`) | Phase 7 upgraded multi-silhouette studio vectors (`26` subcategory form factors, flavor palettes, zero internal SKU/weight overlays) |
| **Category Aisle Art** | `frontend/public/images/categories/<slug>.svg` | `10` | SVG (`400x400`) | High-contrast packaging illustrations across all 10 supermarket aisles |
| **Fallback Image** | `frontend/public/images/products/placeholder.svg` | `1` | SVG (`400x400`) | Automatic `onError` UI fallback |

## 2. Catalogue Preservation Guarantee
- `basketiq_catalogue_v1.json` (`10` categories, `180` SKUs, all INR prices, `SYNTHETIC_DEMO` cost prices, descriptions, and dietary tags) was preserved intact with zero product ID or pricing mutations.
- All `191` SVG assets passed strict `xml.etree.ElementTree` XML validation cleanly (`bad: []`).
