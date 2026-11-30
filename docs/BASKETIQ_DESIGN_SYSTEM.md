# BasketIQ — Design System Specification (Phase 7)

**Objective:** Refined editorial supermarket aesthetic built on high-contrast light-mode tokens, projector legibility (`1366x768`, `1920x1080`), and WCAG-aligned focus/motion accessibility.

## 1. Semantic Colour Tokens ([index.css](file:///c:/Users/91799/Desktop/mba1/frontend/src/index.css), [tailwind.config.js](file:///c:/Users/91799/Desktop/mba1/frontend/tailwind.config.js))
| Token | Value | Usage |
|---|---|---|
| `--bq-forest` (`brand-900`) | `#10271F` | Hero container, primary CTAs, footer background, active chips |
| `--bq-forest-interactive` (`brand-600/700`) | `#1F5E4B` / `#1B4D3E` | Links, hovers, focus borders, accents |
| `--bq-lime` (`limeaccent`) | `#A3E635` | Hero primary button, highlight text inside `#10271F` surfaces, CTA icon highlights |
| `--bq-ivory` (`ivory`) | `#FAFAF5` | Page canvas background, soft secondary surfaces |
| `--bq-cream` (`cream`) | `#F4F2EA` | Warm secondary subtle containers |
| `--bq-charcoal` (`charcoal`) | `#18201B` | Primary headings, prices, body copy |
| `--bq-surface` (`white`) | `#FFFFFF` | Cards, drawers, modals, inputs |
| `--bq-border` (`slateborder`) | `#E5E7E3` | Subtle 1px structural borders across cards and drawers |

## 2. Typography, Radii & Elevation
- **Font:** `Plus Jakarta Sans`, falling back cleanly to `system-ui, -apple-system, 'Segoe UI', sans-serif` (zero new remote font dependencies added).
- **Scale:** Page titles `2xl–3xl` (`800–900`), Section headings `xl–2xl`, Product titles `sm` (`700`), INR prices `base–3xl` (`800–900`), Metadata `11px–12px` (`>= #4B5563` contrast).
- **Shadows & Radii:** `rounded-xl` buttons/inputs, `rounded-2xl` product cards, `rounded-3xl` showcase panels; subtle calibrated shadows `shadow-card`, `shadow-cardHover`, and `shadow-drawer`.
- **Accessibility & Motion:** Explicit `:focus-visible` outline (`2px solid #1F5E4B`), no hover-only critical actions, and `bq-fade-up` wrapped inside `@media (prefers-reduced-motion: no-preference)`.
