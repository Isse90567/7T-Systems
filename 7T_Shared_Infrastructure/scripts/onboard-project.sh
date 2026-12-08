#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENV_FILE="${1:-$ROOT/env/shared/.env}"

bash "$ROOT/scripts/provision-project.sh" "$ENV_FILE"

set -a
. "$ENV_FILE"
set +a

NAMESPACE="${TEMPORAL_NAMESPACE:-${PROJECT_ID//_/-}}"
if docker exec 7t-shared-temporal temporal operator namespace describe \
      --address shared-temporal:7233 --namespace "$NAMESPACE" >/dev/null 2>&1; then
  echo "Temporal namespace already exists: $NAMESPACE"
else
  docker exec 7t-shared-temporal temporal operator namespace create \
    --address shared-temporal:7233 --retention "${TEMPORAL_RETENTION:-72h}" "$NAMESPACE"
fi

echo "Redis users are declared in REDIS_PROJECT_USERS in the shared env file."
echo "Restart the shared Redis service after adding a new project user."
