# BasketIQ — Final Security & Privacy Verification

| Security / Privacy Control | Verification Evidence | Status |
| :--- | :--- | :--- |
| **Authentication & Admin RBAC** | `SecurityConfig.java`, `AdminResearchLabControllerTest` (`403` on unauthenticated & `ROLE_USER` requests to `/api/admin/research-lab/**`) | **Verified** |
| **Internal Service Authentication** | `InternalServiceAuthFilter` + `verify_secret` in `ai-service/main.py` (`SecurityIntegrationTest` + `test_security_and_api.py`) | **Verified** |
| **CSV Upload Bounds & Safe Filenames** | `MAX_UPLOAD_BYTES = 5 MB`, `MAX_UPLOAD_ROWS = 50,000`, `_SESSION_ID_RE`, `_sanitize_filename` in `research_lab.py` + `AdminResearchLabController.java` (`400` on empty/oversized) | **Verified** |
| **Demonstration Transaction Isolation** | `DemoControllerTest`: unauthenticated `POST /api/demo/simulate-purchase` returns `403`; authenticated simulation writes only `demo_transactions`, leaving `orders` count & `Product.stockQuantity` unchanged | **Verified** |
| **Customer Privacy & Cost/PII Stripping** | `RecommendationController.sanitizePublicProduct` sets `costPrice = null`, `costPriceSource = null`; `customerId` always derived from `UserPrincipal` JWT | **Verified** |
| **Credential Leakage Scan** | `Select-String` across `frontend/src/**/*.js(x)` and `backend/src/main/resources/application*.yml`: **0 matches** for API keys, live payment keys, or private keys | **Verified** |
