#!/bin/sh
set -eu

ACL_FILE=/tmp/redis-acl.conf
: "${SHARED_REDIS_PASSWORD:?SHARED_REDIS_PASSWORD is required}"

{
  printf 'user default on >%s ~* &* +@all\n' "$SHARED_REDIS_PASSWORD"
  if [ -n "${REDIS_PROJECT_USERS:-}" ]; then
    printf '%s\n' "$REDIS_PROJECT_USERS" | tr ';' '\n' | while IFS=: read -r user pass pattern; do
      [ -n "$user" ] || continue
      printf 'user %s on >%s ~%s:* +@all -@dangerous\n' "$user" "$pass" "$pattern"
    done
  fi
} > "$ACL_FILE"

chmod 600 "$ACL_FILE"
exec redis-server /usr/local/etc/redis/redis.conf --aclfile "$ACL_FILE"
