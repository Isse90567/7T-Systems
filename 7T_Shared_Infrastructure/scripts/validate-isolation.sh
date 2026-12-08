#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
ENV_FILE="${1:-$ROOT/env/shared/.env}"
set -a
. "$ENV_FILE"
set +a

pass=0
fail=0
check() {
  local name="$1"; shift
  if "$@" >/dev/null 2>&1; then
    echo "PASS: $name"; pass=$((pass+1))
  else
    echo "FAIL: $name"; fail=$((fail+1))
  fi
}

expect_fail() {
  local name="$1"; shift
  if "$@" >/dev/null 2>&1; then
    echo "FAIL: $name"; fail=$((fail+1))
  else
    echo "PASS: $name"; pass=$((pass+1))
  fi
}

pg_connect() {
  local user="$1" pass="$2" db="$3"
  docker exec -e PGPASSWORD="$pass" 7t-shared-postgres \
    psql -U "$user" -d "$db" -tAc 'select 1'
}

redis_cmd() {
  local user="$1" pass="$2"; shift 2
  docker exec 7t-shared-redis redis-cli --user "$user" --pass "$pass" \
    --no-auth-warning "$@"
}

redis_denied() {
  local user="$1" pass="$2"; shift 2
  local out
  out="$(redis_cmd "$user" "$pass" "$@" 2>&1)" || true
  [[ "$out" == *NOPERM* ]]
}

health_db_pass="${HEALTH_DEMO_DB_PASSWORD:-}"
spot_redis_pass="$(printf '%s' "$REDIS_PROJECT_USERS" | tr ';' '\n' | awk -F: '$1=="spot_automation"{print $2}')"
health_redis_pass="$(printf '%s' "$REDIS_PROJECT_USERS" | tr ';' '\n' | awk -F: '$1=="health_demo"{print $2}')"

check "health_demo connects to own database" pg_connect health_demo "$health_db_pass" health_demo
expect_fail "health_demo cannot connect to shared_registry" pg_connect health_demo "$health_db_pass" shared_registry
check "spot_automation can write own Redis prefix" redis_cmd spot_automation "$spot_redis_pass" SET spot_automation:isolation ok
check "spot_automation cannot write other Redis prefix" redis_denied spot_automation "$spot_redis_pass" SET other:isolation bad
check "health_demo can write own Redis prefix" redis_cmd health_demo "$health_redis_pass" SET health_demo:isolation ok
check "health_demo cannot write other Redis prefix" redis_denied health_demo "$health_redis_pass" SET spot_automation:isolation bad

echo "Result: ${pass} passed, ${fail} failed"
[ "$fail" -eq 0 ]
