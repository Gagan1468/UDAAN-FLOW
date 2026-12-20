#!/usr/bin/env bash
set -euo pipefail

CRON_LINE="0 2 * * * BACKUP_ENCRYPTION_KEY=\${BACKUP_ENCRYPTION_KEY} S3_BACKUP_BUCKET=\${S3_BACKUP_BUCKET:-} /opt/udaan-flow/deploy/scripts/backup_db.sh >> /var/log/udaan_backup.log 2>&1"
(crontab -l 2>/dev/null | grep -v "backup_db.sh"; echo "${CRON_LINE}") | crontab -
echo "Installed daily 02:00 UTC PostgreSQL backup cron."
