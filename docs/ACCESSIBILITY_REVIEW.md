# Accessibility Review & Improvements (Phase 7)

## 1. Improvements Implemented & Browser-Verified
- **Keyboard Focus Indicators:** Global `:focus-visible` `2px solid #1F5E4B` outline (`index.css`) across links, buttons, inputs, selects, and textareas.
- **Landmark & Semantic Structure:** Resolved nested `<main>` inside `<main>` on `CataloguePage.jsx` (converted inner container to `<section aria-label="Product Results">`), added semantic `<article>` product/order cards, breadcrumb `<nav aria-label="Breadcrumb">`, and listbox `role="listbox"` / `aria-selected` keyboard navigation (`ArrowDown`/`ArrowUp`/`Enter`/`Escape`) inside `Navbar` search suggestions.
- **Accessible Labels & Controls:** Linked every form input on `LoginPage`, `RegisterPage`, `CheckoutPage`, and `ProfilePage` with explicit `htmlFor`/`id`; added `Show`/`Hide` password toggle buttons with descriptive `aria-label`; added `aria-label` quantity steppers on `ProductCard` and `CartDrawer`; fixed navbar cart button grammar (`"1 item"` vs `"items"`).
- **Dialogs, Motion & Non-Blocking Feedback:** Added `role="dialog"`, `aria-modal="true"`, Escape dismissal, and body scroll lock on `CartDrawer`; replaced blocking native `alert()`/`window.confirm()` calls with non-blocking `role="status"` toast notifications and inline delete/cancel confirmation; preserved `@media (prefers-reduced-motion: reduce)` support.

## 2. Remaining Known Limitations
- Full WCAG 2.1 AA formal compliance audit across all admin analytics tables and `AiAssistantDrawer` (notably `AiAssistantDrawer`'s container lacks explicit `role="dialog"` during Phase 7 since full Phase 8 assistant overhaul is deferred) has not been executed and is not claimed.
- Color contrast relies on checked tailwind tokens (`#18201B` / `#10271F` on `#FFFFFF` / `#FAFAF5`) rather than an automated axe-core CI audit tool.
