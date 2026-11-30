# BasketIQ Storefront Architecture (Phase 7)

## 1. Component & Route Map ([App.jsx](file:///c:/Users/91799/Desktop/mba1/frontend/src/App.jsx))
| Route | Page / Component | Access | Key Functionality |
|---|---|---|---|
| `/` | `HomePage.jsx` | Public | Editorial hero + photo, 10 category cards, conditional personalized strip (only when history exists), diverse Essentials grid, Discover Smart Pairings, 4-pillar guide |
| `/catalogue` | `CataloguePage.jsx` | Public | Breadcrumbs, collapsible `<lg` filters, keyword/aisle/price/stock/dietary filters, backend sorting, pagination |
| `/products/:id` | `ProductDetailPage.jsx` | Public | Packshot artwork, stock/dietary pills, qty & Add to Basket, Enhanced MBA `Frequently Bought Together` + `RecommendationExplainPopover`, customer reviews |
| `/login`, `/register` | `LoginPage.jsx`, `RegisterPage.jsx` | Public | Split brand showcase + accessible auth form with password visibility toggle |
| `/shopping-lists` | `ShoppingListsPage.jsx` | Auth (`USER/ADMIN`) | Create/delete saved pantry lists, 1-click transfer to cart |
| `/checkout` | `CheckoutPage.jsx` | Auth (`USER/ADMIN`) | Empty-start delivery details, order summary, isolated `simulationMode` & live Razorpay verification |
| `/orders` | `OrderHistoryPage.jsx` | Auth (`USER/ADMIN`) | Verified orders list, inline confirmation cancel, 1-click reorder |
| `/profile` | `ProfilePage.jsx` | Auth (`USER/ADMIN`) | Account summary, quick navigation, accessible password update, Sign Out |
| `/admin` | `AdminDashboardPage.jsx` | Auth (`ROLE_ADMIN`) | Product/order management, Phase 4 Rule Inspector, Phase 5 Customer Intelligence, Phase 6 BVS Inspector |

## 2. Shared UI Infrastructure
- **`CartContext.jsx`:** Synchronizes authenticated server cart + non-blocking accessible `ToastBanner` notifications (replacing native browser `alert`/`confirm`).
- **`Navbar.jsx`:** Sticky navigation bar (`Aisles` menu, debounced `260ms` search suggestions listbox synced with `?search=`, subtotal badge, mobile drawer).
- **`ProductCard.jsx` & `RecommendationExplainPopover.jsx`:** Reusable card enforcing zero overlays on SVG packaging and progressive disclosure (`Why this?`).
