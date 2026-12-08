#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENV_FILE="${1:-$ROOT/env/shared/.env}"
PROJECT_ID="${2:?usage: backup-postgres.sh <env-file> <project_id> [outfile]}"
OUT="${3:-$ROOT/backups/${PROJECT_ID}-$(date -u +%Y%m%dT%H%M%SZ).sql}"
set -a
. "$ENV_FILE"
set +a
mkdir -p "$(dirname "$OUT")"
docker exec -e PGPASSWORD="$SHARED_POSTGRES_PASSWORD" 7t-shared-postgres \
  pg_dump -U "$SHARED_POSTGRES_USER" -d "$PROJECT_ID" > "$OUT"
echo "Backup written: $OUT"
