# Udaan Flow — Production Deployment, Backup & Incident Recovery Runbook

## 1. Pre-Deployment Checklist
1. Copy `deploy/.env.example` to `deploy/.env` and generate unique `SECRET_KEY`, `MFA_ENCRYPTION_KEY`, `POSTGRES_PASSWORD`, and `REDIS_PASSWORD`.
2. Ensure firewall rules only expose ports `80` and `443` (Caddy). `postgres` and `redis` are isolated on `internal_net` with no host port bindings.
3. Update `deploy/Caddyfile` with your production domain.

## 2. Build, Migrate & Launch
```bash
cd deploy
docker compose --env-file .env up -d --build
docker compose --env-file .env exec api alembic upgrade head
```

Verify health endpoint:
```bash
curl -fsS https://admin.udaanflow.in/healthz
```

## 3. Monitoring & Logging
- **Health Check**: `GET /healthz` returns `{"status": "ok", "service": "udaan-flow-api"}`.
- **Structured Request Tracing**: Every API response includes `X-Request-ID`.
- **Audit Logs**: All auth failures, MFA events, administrator appointments/revocations, device revocations, and enquiry changes are persisted in `audit_logs` (viewable by Owners in the Owner Security Panel).

## 4. Encrypted Backups & Restoration Drill
Run an encrypted backup:
```bash
export BACKUP_ENCRYPTION_KEY="<strong-passphrase>"
bash deploy/scripts/backup_db.sh
```

Test restoration into a staging/recovery database before relying on a backup:
```bash
export BACKUP_ENCRYPTION_KEY="<strong-passphrase>"
bash deploy/scripts/restore_db.sh backups/udaan_flow_<timestamp>.sql.gz.enc
```

## 5. Security Incident Response Procedure
1. **Suspected Compromised Admin/Staff Account**:
   - Owner revokes the administrator appointment or staff status in the Owner Security Panel (`POST /api/v1/admin-appointments/{id}/revoke`), immediately invalidating all active sessions in PostgreSQL and Redis.
2. **Suspected Lost/Stolen Device**:
   - Revoke the device in Owner Security Panel (`DELETE /api/v1/devices/{id}`), invalidating all sessions tied to that device.
3. **Key / Secret Rotation**:
   - Rotate `SECRET_KEY` or `MFA_ENCRYPTION_KEY` in `deploy/.env` and restart `api` and `worker` containers (`docker compose up -d api worker`).
