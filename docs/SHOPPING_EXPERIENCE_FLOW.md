# End-to-End Shopping Experience Flow (Phase 7)

1. **Discovery (`/` & `/catalogue`):**
   - Anonymous or authenticated shopper explores the hero centerpiece, clicks any of the 10 aisle cards (`Shop by Category`), or searches live via `Navbar.jsx` debounced suggestions (`260ms`, keyboard Arrow/Enter navigation) synced cleanly with `?search=`.
   - `CataloguePage.jsx` supports category breadcrumbs, collapsible filters on mobile/tablet (`<lg`), price range filters, dietary/household attribute selection, in-stock filtering, backend sorting (`id`, `price`, `name`), and pagination across all 180 active SKUs.
2. **Product Inspection & Recommendation Disclosure (`/products/:id`):**
   - Shoppers inspect studio packshot artwork, real stock counts, dietary tags, verified reviews, and genuine Enhanced MBA `"Frequently Bought Together"` cards with expandable `"Why this?"` reasoning.
3. **Cart & Cross-Sell Loop (`CartDrawer.jsx`):**
   - Adding an item triggers a non-blocking accessible toast (`CartContext.jsx` / `ToastBanner`); unauthenticated clicks offer an inline `"Sign in"` shortcut rather than a blocking `alert()`.
   - `CartDrawer` dynamically loads complementary `Smart Basket Pairings`, prevents suggesting items already in the cart, locks background scroll cleanly, and supports `Escape` dismissal.
4. **Saved Lists, Checkout & Account (`/shopping-lists`, `/checkout`, `/orders`, `/profile`):**
   - Authenticated shoppers create recurring lists (`Monthly Pantry`), transfer lists into the cart, complete empty-start delivery entry (`42 Residency Test Road, Hyd`, 10-digit mobile validation), execute server-verified Razorpay checkout (`simulationMode` in isolated `test` profile or Razorpay modal in live/sandbox mode), review order status, inline-confirm order cancellations, reorder past purchases, and manage passwords.
