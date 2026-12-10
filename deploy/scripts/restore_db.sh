#!/usr/bin/env bash
set -euo pipefail

if [ "$#" -lt 1 ]; then
  echo "Usage: $0 <path-to-encrypted-backup.sql.gz.enc>" >&2
  exit 1
fi

BACKUP_FILE="$1"

if [ -z "${BACKUP_ENCRYPTION_KEY:-}" ]; then
  echo "ERROR: BACKUP_ENCRYPTION_KEY must be set." >&2
  exit 1
fi

openssl enc -d -aes-256-cbc -pbkdf2 -in "${BACKUP_FILE}" -pass env:BACKUP_ENCRYPTION_KEY \
  | gunzip \
  | docker compose -f deploy/docker-compose.yml exec -T postgres \
    psql -U "${POSTGRES_USER:-udaan_app}" -d "${POSTGRES_DB:-udaan_flow}"

echo "Backup restored. Verifying core table counts..."
docker compose -f deploy/docker-compose.yml exec -T postgres \
  psql -U "${POSTGRES_USER:-udaan_app}" -d "${POSTGRES_DB:-udaan_flow}" \
  -c "SELECT count(*) AS institutes FROM institutes; SELECT count(*) AS enquiries FROM enquiries;"
