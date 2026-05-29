#!/bin/bash
# backup.sh — Run via cron: 0 2 * * * /opt/blog-app/scripts/backup.sh
# Backs up MySQL database to S3.

set -euo pipefail

# Load env
source /opt/blog-app/.env 2>/dev/null || true

TIMESTAMP=$(date +%Y%m%d_%H%M%S)
DB_NAME="${DB_NAME:-blogdb}"
DB_USER="${DB_USER:-bloguser}"
DB_PASS="${DB_PASS:-blogpass}"
DB_HOST="${DB_HOST:-localhost}"
S3_BUCKET="${S3_BUCKET:-your-bucket}"
BACKUP_DIR="/tmp/blog_backups"

mkdir -p "$BACKUP_DIR"

echo "[$(date)] Starting backup..."

# Dump database
DUMP_FILE="$BACKUP_DIR/db_${TIMESTAMP}.sql.gz"
mysqldump -h "$DB_HOST" -u "$DB_USER" -p"$DB_PASS" "$DB_NAME" | gzip > "$DUMP_FILE"
echo "[$(date)] DB dump created: $DUMP_FILE"

# Upload to S3
aws s3 cp "$DUMP_FILE" "s3://${S3_BUCKET}/backups/db/" --region "${AWS_REGION:-us-east-1}"
echo "[$(date)] Uploaded to S3."

# Cleanup local files older than 3 days
find "$BACKUP_DIR" -name "*.gz" -mtime +3 -delete

echo "[$(date)] Backup complete."
