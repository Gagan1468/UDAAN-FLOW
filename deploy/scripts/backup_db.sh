#!/usr/bin/env bash
set -euo pipefail

BACKUP_DIR="${BACKUP_DIR:-/opt/udaan-flow/backups}"
TIMESTAMP="$(date -u +%Y%m%dT%H%M%SZ)"
OUT_FILE="${BACKUP_DIR}/udaan_flow_${TIMESTAMP}.sql.gz.enc"
COMPOSE_FILE="${COMPOSE_FILE:-/opt/udaan-flow/deploy/docker-compose.yml}"

if [ -z "${BACKUP_ENCRYPTION_KEY:-}" ]; then
  echo "ERROR: BACKUP_ENCRYPTION_KEY must be set." >&2
  exit 1
fi

mkdir -p "${BACKUP_DIR}"

docker compose -f "${COMPOSE_FILE}" exec -T postgres \
  pg_dump -U "${POSTGRES_USER:-udaan_app}" -d "${POSTGRES_DB:-udaan_flow}" --clean --if-exists \
  | gzip -9 \
  | openssl enc -aes-256-cbc -pbkdf2 -salt -pass env:BACKUP_ENCRYPTION_KEY -out "${OUT_FILE}"

echo "Encrypted backup written to ${OUT_FILE}"

if [ -n "${S3_BACKUP_BUCKET:-}" ]; then
  aws s3 cp "${OUT_FILE}" "s3://${S3_BACKUP_BUCKET}/postgres/$(basename "${OUT_FILE}")" --only-show-errors
  echo "Uploaded backup to s3://${S3_BACKUP_BUCKET}/postgres/$(basename "${OUT_FILE}")"
fi

# Retain last 14 days locally
find "${BACKUP_DIR}" -type f -name "udaan_flow_*.sql.gz.enc" -mtime +14 -delete
