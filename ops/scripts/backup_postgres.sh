#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
TS="$(date +%Y%m%d_%H%M%S)"
BACKUP_DIR="${ROOT_DIR}/data/backups/postgres"
RETENTION_DAYS="${RETENTION_DAYS:-14}"

mkdir -p "$BACKUP_DIR"

OUT_FILE="${BACKUP_DIR}/cabinet_${TS}.sql.gz"

echo "[backup] writing ${OUT_FILE}"
cd "$ROOT_DIR"

sudo docker compose -f docker-compose_mvp.yml exec -T postgres \
  sh -lc 'pg_dump -U "$POSTGRES_USER" "$POSTGRES_DB"' | gzip -9 > "$OUT_FILE"

# Basic integrity check
if gzip -t "$OUT_FILE"; then
  echo "[backup] integrity check ok"
else
  echo "[backup] integrity check failed" >&2
  exit 1
fi

# Retention cleanup
find "$BACKUP_DIR" -type f -name 'cabinet_*.sql.gz' -mtime +"$RETENTION_DAYS" -delete

echo "[backup] done"
