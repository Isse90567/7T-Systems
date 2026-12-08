#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENV_FILE="${1:-$ROOT/env/shared/.env}"
PROJECT_ID="${2:?usage: restore-postgres.sh <env-file> <target_db> <backup.sql>}"
BACKUP="${3:?usage: restore-postgres.sh <env-file> <target_db> <backup.sql>}"
set -a
. "$ENV_FILE"
set +a
docker exec -i -e PGPASSWORD="$SHARED_POSTGRES_PASSWORD" 7t-shared-postgres \
  psql -U "$SHARED_POSTGRES_USER" -d "$PROJECT_ID" -v ON_ERROR_STOP=1 < "$BACKUP"
echo "Restore completed into: $PROJECT_ID"
