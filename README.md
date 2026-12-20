# Udaan Flow — Smart Institute Operating System

**Built by Udaan Tech Solutions**  
*"Every Presence Counts. Every Rupee Flows."*

Udaan Flow is a multi-tenant SaaS platform for coaching institutes, academies, and schools that unifies **digital admissions**, **daily & face attendance**, **OTP-verified parent-ward linking**, **pay-per-present UPI / QR fee settlement**, **per-institute custom app UI**, **in-app APK auto-updates**, and **crash/bug reporting**.

---

## Live Endpoints

| Surface | URL |
|---|---|
| Public Landing & APK Download | https://udaan-flow.vercel.app |
| Admin Web & Developer Panel (Amplify) | https://preview-2awr--udaan-flow-admin.amplify.app |
| Production Backend API (EC2 + Caddy) | https://54-253-39-172.sslip.io |
| GitHub Repository | https://github.com/Gagan1468/UDAAN-FLOW |

---

## Repository Structure

```text
UdaanFlow/
├── backend/                  # FastAPI + Async SQLAlchemy + PostgreSQL + Redis + ARQ worker
│   ├── alembic/              # Database migrations
│   └── app/
│       ├── api/v1/           # auth, institutes, enquiries, admin_ops, autopay, payments,
│       │                     # parent_ops, developer_ops, app_version, privacy_ops, security_ops
│       ├── core/             # config, database, security, rbac, redis_store, audit, seed
│       └── models/           # SQLAlchemy ORM models (entities.py)
├── admin-web/                # Next.js 15 Restricted Admin Portal & Developer Console
│   └── src/app/              # /login, /mfa, /dashboard, /courses, /enquiries, /autopay,
│                             # /staff, /security, /settings, /profile,
│                             # /developer, /developer/institutes/[id]
├── landing-web/              # Next.js 15 Landing Page, /pricing (Paddle), & APK hosting
│   └── public/downloads/     # udaan-flow.apk (v1.0.5)
├── android/                  # Native Kotlin + Jetpack Compose Android App (com.udaanflow.app)
│   └── app/src/main/java/com/udaanflow/app/
│       ├── crash/            # CrashReporter (uncaught exception capture)
│       ├── data/             # ApiClient (OkHttp + kotlinx.serialization) & Models
│       ├── security/         # SecureTokenStore (EncryptedSharedPreferences) & CredentialHelper
│       ├── ui/               # Compose themes, components, Auth/MainFlow/Profile screens
│       └── update/           # AppUpdater (in-app APK downloader + FileProvider installer)
├── face-attendance-service/  # Face attendance Python microservice
├── deploy/                   # Docker Compose production stack (Caddy, API, Worker, Postgres, Redis, Web)
├── docs/                     # Executive brochure (UdaanFlow_Director_Brochure.html)
├── Portfolio/                # Standalone Three.js 3D container-crane portfolio (index.html)
└── video/                    # 60 FPS Skia/FFmpeg ad renderer & After Effects 2025 ExtendScript
```

---

## Key Features

### 1. Multi-Tenant & Developer Panel (`/developer`)
- **Institute Provisioning:** Create new coaching institutes with owner credentials, daily fee rate (`INR`), and settlement UPI VPA (`POST /api/v1/developer/institutes`).
- **Per-Institute Custom App UI (`/developer/institutes/[id]`):** Customize header title, accent color (`hex`), hero badge, welcome banner, notice card, custom action button/URL, and module toggles (`PUT /api/v1/developer/institutes/{id}/ui`). Changes apply **only** to users registered under that institute (`GET /api/v1/institutes/my-ui`), while default core features remain intact.
- **Deactivate / Activate & Delete:** Deactivate (`PATCH /api/v1/developer/institutes/{id}/status`) or permanently delete (`DELETE /api/v1/developer/institutes/{id}`) institutes.
- **Crash & Bug Reports:** View, resolve, or delete user-submitted app crashes and error reports (`GET /api/v1/developer/error-reports`).

### 2. Android App (`com.udaanflow.app` — v1.0.5 / `versionCode 5`)
- **Persistent Encrypted Session:** Uses `EncryptedSharedPreferences` (`SecureTokenStore`) so users stay signed in across app updates.
- **Deactivation Protection:** If an institute is deactivated, authenticated requests return `403 INSTITUTE_DEACTIVATED`, automatically clearing the local session and showing the **Institute Deactivated** screen with **Sign Up** and **Sign In** options.
- **In-App Auto-Updater:** Checks `GET /api/v1/app/version` on launch; if a newer `version_code` is published, downloads the APK with progress and opens Android's package installer via `FileProvider`.
- **Crash & Error Reporting:** Global uncaught exception handler (`CrashReporter.kt`), automatic `5xx`/network error prompt, and manual **Report a Problem / Bug** button in **Help & Support** (`POST /api/v1/app/report-error`).

### 3. Security & Payments
- Argon2id password hashing, TOTP MFA for Owners/Administrators, CSRF cookie/header checks, and PostgreSQL Row-Level Security (`set_tenant_context`).
- Attendance-gated daily fee calculation with holiday exclusions, custom institute UPI QR codes, and Razorpay/UPI settlement support.

---

## Local Development Setup

### 1. Backend (`FastAPI`)
```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```

### 2. Admin Web (`Next.js` — Port 3000)
```powershell
cd admin-web
npm install
npm run dev
```

### 3. Landing Web (`Next.js` — Port 3001)
```powershell
cd landing-web
npm install
npm run dev -- -p 3001
```

### 4. Android App (`Kotlin / Jetpack Compose`)
Open `android/` in Android Studio or build from CLI:
```powershell
cd android
.\gradlew.bat assembleDebug
```
Output APK: `android/app/build/outputs/apk/debug/app-debug.apk`

---

## Production Deployment (`deploy/`)

1. Copy `deploy/.env.example` to `deploy/.env` and configure production secrets (`POSTGRES_PASSWORD`, `REDIS_PASSWORD`, `SECRET_KEY`, `MFA_ENCRYPTION_KEY`, `DEVELOPER_PANEL_KEY`, `RAZORPAY_*`).
2. Start the full stack:
```bash
cd deploy
docker compose up -d --build
docker compose exec api alembic upgrade head
```

---

## License & Ownership
Developed and maintained by **Udaan Tech Solutions**.
