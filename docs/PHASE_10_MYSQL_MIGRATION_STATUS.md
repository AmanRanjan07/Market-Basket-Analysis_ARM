# Phase 10.1 — MySQL Development Database Persistence Status

**BasketIQ | KL University CSE-1 Batch 95 | Use Case DSCI-07**
**Checked: 2026-11-27**

---

## Status: PARTIAL / BLOCKED (Owner MySQL Credentials Required)

- **Observed Local Service State:** `MySQL80` and `MYSQL94` Windows services are running (`mysqld`, PID 6452, listening on port `3306`).
- **Configuration File:** `backend/src/main/resources/application-dev.properties` configures:
  - `spring.datasource.url=${SPRING_DATASOURCE_URL:jdbc:mysql://localhost:3306/smart_grocery?createDatabaseIfNotExist=true&useUnicode=true&characterEncoding=UTF-8&serverTimezone=UTC&allowPublicKeyRetrieval=true&useSSL=false}`
  - `spring.datasource.username=${SPRING_DATASOURCE_USERNAME:root}`
  - `spring.datasource.password=${SPRING_DATASOURCE_PASSWORD:}`
  - `spring.jpa.hibernate.ddl-auto=validate`
  - `spring.flyway.enabled=true` (`classpath:db/migration`)
- **Environment Probe:** `SPRING_DATASOURCE_URL`, `SPRING_DATASOURCE_USERNAME`, and `SPRING_DATASOURCE_PASSWORD` are not set in the current process environment. Probing `--spring.profiles.active=dev` without owner credentials stalled at `HikariPool-1 - Starting...` and was not forced or bypassed.
- **H2 vs MySQL Distinction:** All 61 Java tests and live local stack verification ran against the **H2 in-memory `test` profile** (`spring.flyway.enabled=false`). H2 results do **not** constitute MySQL `dev` schema migration verification.

---

## Safe Local Setup Instructions for Owner

Set the following environment variables in your shell (or local untracked `.env`) before starting Spring Boot with `--spring.profiles.active=dev`:

```powershell
$env:SPRING_DATASOURCE_URL      = "jdbc:mysql://localhost:3306/smart_grocery?createDatabaseIfNotExist=true&useUnicode=true&characterEncoding=UTF-8&serverTimezone=UTC&allowPublicKeyRetrieval=true&useSSL=false"
$env:SPRING_DATASOURCE_USERNAME = "root"
$env:SPRING_DATASOURCE_PASSWORD = "<your-local-mysql-password>"
$env:JWT_SECRET                 = "<minimum-32-char-random-secret>"
$env:INTERNAL_SERVICE_SECRET    = "<shared-secret-matching-AI_INTERNAL_KEY>"
```

Then run Flyway validation and startup:
```powershell
mvn -f backend/pom.xml spring-boot:run "-Dspring-boot.run.arguments=--spring.profiles.active=dev"
```
