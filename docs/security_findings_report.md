# Udaan Flow — Phase 5: OWASP Security Verification & Findings Report

**Assessment Date:** 2026-12-08  
**Scope:** FastAPI Backend (`backend/`), Next.js Admin Dashboard (`admin-web/`), Android Application (`android/`)

---

## 1. Automated Verification Summary

| Check | Tool / Suite | Scope | Result |
| :--- | :--- | :--- | :--- |
| **Backend Functional & Security Tests** | `pytest -v backend/tests` | Auth, TOTP MFA, brute-force lockout, IP allowlist + MFA recovery, CSRF, RBAC, Admin Appointment revocation, file-upload magic bytes, BOLA/IDOR, SQLi safety, cross-tenant & guardian isolation, idempotency, mass assignment | **11 / 11 Passed** (in-process SQLite + InMemoryRedis) |
| **Admin Web Build & Type Check** | `npm.cmd run build` | All 12 Next.js App Router pages, TypeScript strict mode, ESLint | **Passed** |
| **Dependency Vulnerability Scan** | `npm.cmd audit` | `admin-web` npm dependency tree (104 packages) | **2 findings** (`postcss <=8.5.22` nested under `next`, 1 high / 1 moderate) |
| **Secret Scan** | PowerShell regex scan | All source files outside `.venv` / `node_modules` / `.next` | **0 hardcoded secrets** |
| **Android Build / Instrumentation** | Gradle / Android SDK | Android Kotlin + Jetpack Compose project | **Not executed locally** (JDK/Android SDK not installed on host) |

---

## 2. OWASP Checklist Coverage

- **OWASP API Security Top 10**:
  - *API1 BOLA / IDOR*: Mitigated via server-derived `institute_id`, per-resource ownership checks (`_assert_enquiry_access`, device ownership check), and PostgreSQL RLS policies in `0001_initial_schema.py`. Verified by `test_cross_tenant_isolation`, `test_student_and_guardian_isolation`, `test_guardian_link_verification_boundary`, and `test_device_bola_protection`.
  - *API2 Broken Authentication*: Mitigated via Argon2id (`time_cost=3, memory_cost=65536`), progressive lockout, Redis rate limiting, TOTP MFA for Owners/Admins, opaque hashed session tokens, and immediate Redis + DB revocation on `logout-all` or admin revocation.
  - *API3 Broken Object Property Level Authorization*: Mitigated via Pydantic v2 `ConfigDict(extra="forbid")` (`StrictSchema`). Verified by `test_enquiry_workflow_idempotency_and_mass_assignment`.
  - *API5 Broken Function Level Authorization*: Mitigated via `require_owner()` and `require_permissions(...)` dependencies on every route. Verified by `test_admin_appointment_lifecycle_and_revocation`.
- **OWASP ASVS (Web Dashboard)**:
  - `HttpOnly`, `Secure` (in staging/prod), `SameSite=Lax` cookies; `X-CSRF-Token` HMAC verification on mutating cookie requests (`test_web_cookie_csrf_protection`); strict `Content-Security-Policy`, `X-Frame-Options: DENY`, `X-Content-Type-Options: nosniff`, `Cache-Control: no-store`.
- **OWASP MASVS (Android App)**:
  - Keystore `AES256_GCM` `MasterKey` + `EncryptedSharedPreferences`; Credential Manager integration; `FLAG_SECURE` on sensitive screens (`AccountVerificationScreen`, `SecuritySettingsScreen`); `allowBackup="false"`; cleartext disabled for production domains; no IMEI/MAC collection.

---

## 3. Security Findings Register

| ID | Severity | Affected Component | Description & Evidence | Remediation / Assessment | Status |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **UF-SEC-001** | **High** (Build-time) | `admin-web` (`next` -> `postcss <=8.5.22`) | `npm audit` flagged `postcss <=8.5.22` (nested dependency of `next` 15.5.29) for `sourceMappingURL` / CSS stringify issues. Upgrade requires major bump to `next@16.5.1`. | **Assessed**: PostCSS runs only at build time on static developer-authored Tailwind CSS, never on untrusted user CSS. Schedule `next@16.x` upgrade before public GA. | **Open (Assessed)** |
| **UF-SEC-002** | **Medium** (Environment) | `backend` & `android` verification | PostgreSQL RLS policies (`0001_initial_schema.py`) and Android Gradle release checks were not executed locally because `docker`, `psql`, and `java`/Android SDK are not installed on this workstation. | **Required Gate**: Execute `alembic upgrade head` + RLS cross-tenant test against PostgreSQL 16 and `./gradlew testReleaseUnitTest lintRelease` in CI/staging prior to pilot launch. | **Open (Env Gate)** |
| **UF-SEC-003** | **Informational** | `backend/app/core/config.py` | Dev-only default `secret_key` exists for local `development`/`test` convenience. | **Mitigated**: `validate_production_secrets` validator raises `ValueError` at startup if `environment` is `staging` or `production` with a dev key, `debug=True`, or `cookie_secure=False`. | **Mitigated** |
