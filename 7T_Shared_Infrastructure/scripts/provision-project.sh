#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENV_FILE="${1:-$ROOT/env/shared/.env}"

if [[ ! -f "$ENV_FILE" ]]; then
  echo "Missing shared env file: $ENV_FILE" >&2
  exit 1
fi
set -a
. "$ENV_FILE"
set +a

: "${PROJECT_ID:?PROJECT_ID is required}"
: "${PROJECT_DB_PASSWORD:?PROJECT_DB_PASSWORD is required}"
: "${PROJECT_REDIS_PASSWORD:?PROJECT_REDIS_PASSWORD is required}"
: "${SHARED_POSTGRES_USER:=shared_admin}"
: "${SHARED_POSTGRES_DB:=shared_registry}"

SQL="DO \$\$
BEGIN
  IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname = '${PROJECT_ID}') THEN
    CREATE ROLE ${PROJECT_ID} LOGIN PASSWORD '${PROJECT_DB_PASSWORD}';
  END IF;
END
\$\$;
ALTER ROLE ${PROJECT_ID} PASSWORD '${PROJECT_DB_PASSWORD}';
SELECT 'CREATE DATABASE ${PROJECT_ID} OWNER ${PROJECT_ID}'
WHERE NOT EXISTS (SELECT FROM pg_database WHERE datname = '${PROJECT_ID}')\gexec
REVOKE ALL ON DATABASE ${PROJECT_ID} FROM PUBLIC;
GRANT CONNECT, TEMP ON DATABASE ${PROJECT_ID} TO ${PROJECT_ID};"

if command -v psql >/dev/null 2>&1 && psql --version >/dev/null 2>&1; then
  PGPASSWORD="${SHARED_POSTGRES_PASSWORD:?}" psql \
    -h "${SHARED_POSTGRES_HOST:-127.0.0.1}" \
    -p "${SHARED_POSTGRES_PORT:-55432}" \
    -U "$SHARED_POSTGRES_USER" -d "$SHARED_POSTGRES_DB" \
    -v ON_ERROR_STOP=1 -c "$SQL"
else
  printf '%s\n' "$SQL" | docker exec -i -e PGPASSWORD="${SHARED_POSTGRES_PASSWORD:?}" \
    7t-shared-postgres psql -U "$SHARED_POSTGRES_USER" -d "$SHARED_POSTGRES_DB" \
    -v ON_ERROR_STOP=1
fi

echo "Provisioned database/role for project: ${PROJECT_ID}"
echo "Redis ACL provisioning is separate; see scripts/onboard-project.sh."
