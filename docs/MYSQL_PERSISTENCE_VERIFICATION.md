# BasketIQ — MySQL Persistence Verification Status (Phase 12)

**Status:** `IMPLEMENTED BUT UNVERIFIED` (Blocked on missing local MySQL credentials in environment)

---

## 1. Verified Configuration & Migrations

- **Local MySQL Services Detected:** `MySQL80` (`Running`) and `MYSQL94` (`Running`).
- **Spring Profile (`application-dev.properties`):**
  - `spring.datasource.url=${SPRING_DATASOURCE_URL:jdbc:mysql://localhost:3306/smart_grocery?createDatabaseIfNotExist=true&useUnicode=true&characterEncoding=UTF-8&serverTimezone=UTC&allowPublicKeyRetrieval=true&useSSL=false}`
  - `spring.jpa.hibernate.ddl-auto=validate`
  - `spring.flyway.enabled=true`
- **Flyway Migrations (`backend/src/main/resources/db/migration/`):**
  - `V1__init_schema.sql`
  - `V2__seed_initial_data.sql`
  - `V3__basketiq_catalogue_and_identity_foundation.sql`
  - `V4__add_storefront_visible.sql` (verified via Flyway execution in H2 test profile)

---

## 2. Exact Blocker & Owner Action Required

Environment check confirmed `SPRING_DATASOURCE_URL`, `SPRING_DATASOURCE_USERNAME`, and `SPRING_DATASOURCE_PASSWORD` are `UNSET`. Therefore, live MySQL `dev` boot and restart persistence have **not** been executed (and H2 test runs are explicitly **not** reported as MySQL verification).

To run live MySQL verification locally without exposing secrets:
```powershell
$env:SPRING_PROFILES_ACTIVE = "dev"
$env:SPRING_DATASOURCE_USERNAME = "<your-mysql-user>"
$env:SPRING_DATASOURCE_PASSWORD = "<your-mysql-password>"
mvn -f backend/pom.xml spring-boot:run
```
Once booted, verify registration, 180/80 product counts, cart/checkout persistence, and restart durability against `smart_grocery`.
