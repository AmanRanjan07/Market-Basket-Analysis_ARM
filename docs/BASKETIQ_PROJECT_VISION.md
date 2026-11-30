# BasketIQ — Permanent Project Vision & Architecture Charter

**Product Name:** BasketIQ  
**Product Positioning:** Intelligent Retail Shopping and Analytics Platform  
**Primary Tagline:** Smarter baskets. Better decisions.  
**Secondary Description:** Intelligent shopping powered by enhanced Market Basket Analysis.  
**Official Academic Capstone Title:** Market-Basket Analysis and Association-Rule Mining  
**Institution:** KL University — Department of Computer Science and Engineering (CSE-1), Batch 95, Use Case DSCI-07

---

## 1. Purpose & Research Contribution

BasketIQ transforms a traditional online grocery storefront into a **projector-ready, scientifically defensible B.Tech CSE Data Science capstone platform**.

- **Core Research Contribution:** Enhanced Market-Basket Analysis (FP-Growth / ECLAT association-rule mining) combined with **customer purchasing behaviour, temporal context, product profitability, association stability, and recommendation novelty** via a composite **Business Value Score (BVS)**—rather than relying solely on raw support/confidence/lift or black-box matrix factorization.
- **Role of the Web Platform:** The React + Spring Boot + FastAPI application serves as the live, interactive demonstration of the research methodology—never as a substitute for mathematical rigor.

---

## 2. Preserved Technical Architecture & Compatibility Decisions

To preserve working authentication, cart, checkout, order history, shopping lists, reviews, and admin operations without introducing unnecessary risk:

| Layer | Technology & Port | Compatibility Decision |
|---|---|---|
| **Frontend** | React 18, Vite 5, TailwindCSS, Axios (`5173`) | Customer-facing brand is **BasketIQ**; API routes (`/api/...`) and `smart_grocery_token` localStorage key remain backward-compatible until any explicit auth refactor. |
| **Backend** | Java 21, Spring Boot 3.3.5, Spring Security, JPA, Flyway (`8081`) | Package namespace `com.smartgrocery.*` and REST paths (`/api/**`) are preserved so all controllers, JPA entities, Flyway migrations, and tests remain stable. |
| **Database** | MySQL 8 (`3306`, schema `smart_grocery`) | Existing `smart_grocery` schema and `V1`/`V2` migrations are preserved untouched; future extensions (cost price, identity mapping, analytics metadata) will use additive `V3+` Flyway migrations. |
| **AI Microservice** | Python 3.11.9, FastAPI, Uvicorn, LangChain + Gemini (`8000`) | Bound to `127.0.0.1:8000`, protected by mandatory constant-time `X-Internal-Secret`, and uses explicit `ALLOW_LEGACY_PICKLE_LOAD=false` safety. |
| **Payments & Auth** | Razorpay + Google OAuth 2.0 + JJWT 0.12 | Server-side HMAC-SHA256 verification, order-bound payment checks, mandatory webhook signature verification, and JWKs-based Google ID token validation. |

---

## 3. Permanent Scientific & Data Integrity Commitments

1. **No Fabricated Metrics:** `support`, `confidence`, `lift`, customer segments, temporal trends, profitability margins, and evaluation scores must always be computed from actual data—never hardcoded.
2. **Dataset Provenance & Split Hygiene:** Synthetic benchmark datasets are explicitly labeled as such; training and evaluation sets are strictly separated; temporal order (`order_number` / `created_at`) is respected to prevent leakage.
3. **Explicit Identity Separation:** Historical dataset `user_id` (`1..75`) and `product_id` are never silently conflated with live MySQL `users.id` or newly added `products.id`.
4. **Honest Fallback States:** When association rules or store matches are unavailable (e.g., before Phase 4 or for out-of-stock/unlisted items), the UI and APIs explicitly report unavailability rather than displaying invented lift scores, prices, or stock.

---

## 4. Required Environment Variable Names (No Values)

- **Backend (`backend/.env` or environment):** `SERVER_PORT`, `SPRING_PROFILES_ACTIVE`, `SPRING_DATASOURCE_URL`, `SPRING_DATASOURCE_USERNAME`, `SPRING_DATASOURCE_PASSWORD`, `JWT_SECRET`, `JWT_EXPIRATION_MS`, `INTERNAL_SERVICE_SECRET`, `AI_SERVICE_URL`, `RAZORPAY_KEY_ID`, `RAZORPAY_KEY_SECRET`, `RAZORPAY_WEBHOOK_SECRET`, `RAZORPAY_SIMULATION_ENABLED`, `GOOGLE_CLIENT_ID`, `GOOGLE_CLIENT_SECRET`, `GOOGLE_REDIRECT_URI`, `CORS_ALLOWED_ORIGINS`.
- **AI Service (`ai-service/.env`):** `AI_HOST`, `AI_PORT`, `BACKEND_INTERNAL_URL`, `AI_INTERNAL_KEY`, `AI_CORS_ALLOWED_ORIGINS`, `ALLOW_LEGACY_PICKLE_LOAD`, `GEMINI_API_KEY`, `GEMINI_MODEL`.
- **Frontend (`frontend/.env` — public client values only):** `VITE_API_BASE_URL`, `VITE_RAZORPAY_KEY_ID`, `VITE_GOOGLE_CLIENT_ID`.
