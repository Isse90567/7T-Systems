# Spot Automation Re-Anchoring Migration Record

- Date: 2026-12-04
- Status: completed and validated
- Operator: isse
- Compose project at the time: `crypto` (renamed to `spot-automation` on 2026-12-06)
- Backup root: `/home/isse/backups/7t/spot-automation/2026-12-04-reanchor`
- Rollback: `/home/isse/backups/7t/spot-automation/2026-12-04-reanchor/ROLLBACK.md`

This record documents the deployment-only re-anchoring of Spot Automation from the missing
`/home/isse/Projects/crypto` path to its canonical workspace. No business logic, database schema,
trading behavior, provider integration, API contract, frontend behavior, authentication, or
Temporal workflow was changed.

## 1. Canonical paths

| Item | Path |
| --- | --- |
| Canonical source | `/home/isse/Projects/Somalia_Tech/7T_Systems/Spot_Automation` |
| Canonical deployment | Same directory; run Compose only from here |
| Main Compose file | `docker-compose.yml` (`name: crypto`) |
| Monitoring Compose file | `docker-compose.monitoring.yml` (included by the main file) |
| Runtime environment | `.env` (mode `600`, owner `isse:isse`, SHA-256 `aa22833133b13f0a98ef8b667b9ce8c428530a4dfb3a95ee90cce15bed977edd`) |
| Backup root | `/home/isse/backups/7t/spot-automation/2026-12-04-reanchor` (mode `700`) |
| Previous path | `/home/isse/Projects/crypto` |

The previous path was missing when this work began. A read-only inspection attempt created an
empty stub at `/home/isse/Projects/crypto/monitoring/opentelemetry/config.yml/` on
`2026-12-04 18:54:38`. The stub is not the old deployment, is not used by the running project,
and was left in place because the rules prohibit deleting the legacy directory without approval.

The Compose project name stays `crypto`. Renaming it to `spot-automation` would rename the Docker
networks and volumes and is therefore a separate, approved migration, not part of this change.

## 2. Maintenance window outcome

The window ran on `2026-12-04`, approximately `19:31` to `19:47` local time. It included a
graceful stop, cold volume backups, forced recreation from the canonical workspace, and
validation. Application services were unavailable for roughly 6 minutes; the full window was
about 16 minutes including backups. The shared infrastructure and unrelated projects were not
stopped or changed.

The short notice is stored at `MAINTENANCE_NOTICE.txt` in the backup root.

## 3. What changed and what did not

Changed:

- All 17 `crypto` containers were recreated from the canonical workspace with:

  ```bash
  docker compose -p crypto up -d --force-recreate --no-build --pull never
  ```

- Every container now has `com.docker.compose.project.working_dir` and
  `com.docker.compose.project.config_files` pointing to the canonical workspace.
- Monitoring bind mounts now resolve to the workspace `monitoring/` files instead of the missing
  legacy path.
- The monitoring volumes were reused through their explicit `name:` values.

Not changed:

- Images were not rebuilt and were not pulled. Container image IDs are identical before and after
  the migration.
- No named volume was removed, renamed, or reinitialized. The original `crypto_pgdata` volume is
  in use. The Redis anonymous volume `04564fcafe8dd13a1878250b809ca7aa5f4537ca35f4c27f9597cfe8f4ae5584`
  was reused (it is empty).
- No database schema, trading strategy, provider integration, API contract, frontend source,
  authentication rule, or Temporal workflow was edited.
- No destructive database operation was performed.
- `.env` was not edited; its SHA-256 matches the pre-migration backup.
- No symlink was created as a substitute for re-anchoring.
- The legacy stub was not deleted.

## 4. Current Docker Compose project configuration

Project: `crypto`.
Compose files: `docker-compose.yml` (main, `name: crypto`, includes
`docker-compose.monitoring.yml`) and `docker-compose.monitoring.yml`.

Build contexts and images:

| Service | Image / build | Role |
| --- | --- | --- |
| `postgres` | `postgres:16-alpine` | Project PostgreSQL, database `crypto` |
| `redis` | `redis:7-alpine` | Project Redis, anonymous `/data` volume |
| `temporal` | `temporalio/auto-setup:1.25.2` | Temporal server |
| `temporal-ui` | `temporalio/ui:2.58.1` | Temporal web UI |
| `api` | build `./backend`, image `crypto-api` | FastAPI/uvicorn on `8000` |
| `worker` | build `./backend`, image `crypto-worker` | Temporal worker |
| `frontend` | build `./frontend`, image `crypto-frontend` | Next.js on `3000` |
| `metrics-token-init` | `busybox:1.36` | One-shot metrics token writer |
| `prometheus` | `prom/prometheus:v3.0.0` | Metrics, host ports `9090` and `9091` |
| `grafana` | `grafana/grafana:11.4.0` | Dashboards, host ports `3001` and `3002` |
| `loki` | `grafana/loki:3.3.0` | Logs, host port `3100` |
| `alloy` | `grafana/alloy:v1.12.2` | Docker log collection |
| `otel-collector` | `otel/opentelemetry-collector-contrib:0.114.0` | OTLP/prometheus bridge, host port `8889` |
| `node-exporter` | `prom/node-exporter:v1.8.2` | Host metrics, host port `9100` |
| `cadvisor` | `gcr.io/cadvisor/cadvisor:v0.49.2` | Container metrics, host port `8081` |
| `postgres-exporter` | `quay.io/prometheuscommunity/postgres-exporter:v0.17.1` | Postgres metrics, host port `9187` |
| `blackbox-exporter` | `quay.io/prometheus/blackbox-exporter:v0.25.0` | Probes, host port `9115` |

Dependency chain as defined by Compose:

- `temporal` depends on `postgres` and `redis` being healthy.
- `api` depends on `postgres` and `redis` being healthy and `temporal` being started.
- `worker` depends on `api` being healthy.
- `frontend` depends on `api` being healthy.
- `prometheus` and `otel-collector` depend on `metrics-token-init` completing successfully.
- `grafana` depends on `prometheus` and `loki`; `alloy` depends on `loki`.

Host ports in the live deployment:

- API `8000`, frontend `3000`, Temporal `7233`/`8233`, Temporal UI `8234`
- PostgreSQL `5433` on the host (container `5432`; `POSTGRES_PORT` in `.env`)
- Redis `6379`
- Prometheus `9090` and `9091`, Grafana `3001` and `3002`, Loki `3100`
- OTel `8889`, node-exporter `9100`, cAdvisor `8081`, postgres-exporter `9187`, blackbox `9115`

Networks:

| Network | Members |
| --- | --- |
| `spot-automation_default` | application and monitoring containers that need the app network |
| `spot_automation_monitoring` | monitoring-only containers |

No other Docker project is attached to either network. The `7t-shared_*` networks and volumes
are separate and were not used by this project.

Volumes:

| Volume | Purpose |
| --- | --- |
| `crypto_pgdata` | PostgreSQL data |
| `crypto-monitoring_prometheus_data` | Prometheus TSDB |
| `crypto-monitoring_grafana_data` | Grafana database |
| `crypto-monitoring_loki_data` | Loki data |
| `crypto-monitoring_alloy_data` | Alloy data |
| `crypto-monitoring_metrics_token` | Shared metrics bearer token |
| `04564fcafe8dd13a1878250b809ca7aa5f4537ca35f4c27f9597cfe8f4ae5584` | Redis `/data`, anonymous, empty |

The monitoring volumes were originally created under the project label `crypto-monitoring`. The
monitoring Compose file pins their names explicitly, so the current `crypto` project reuses them.
Docker Compose prints a non-fatal warning that the volumes were created for project
`crypto-monitoring` (expected `crypto`). This is expected; do not recreate the volumes merely to
silence the warning.

## 5. Persistent data and backups

Application data:

- PostgreSQL database `crypto`: `trading_pairs=6`, `alembic_version=0004_trading_lifecycle`,
  29 tables in schema `public`.
- PostgreSQL database `temporal`: 2 namespaces, 2 current internal executions, 26 historical
  executions, 36 tables in schema `public`.
- PostgreSQL database `temporal_visibility`: 3 tables in schema `public`.
- Role `spot_automation_monitor` still has `pg_monitor`.
- Redis is empty (`DBSIZE 0`, `appendonly no`).

All backups are under the backup root:

- `source/spot-automation-source-20261204.tar.gz` - source/config archive, 7,457,145 bytes,
  467 entries, SHA-256 `8e7af388c2af2127e64e952bdf369e37234fa2f25d22fd60689d655915ccf558`.
- `config/env.backup` - `.env` copy, 1,663 bytes, mode `600`,
  SHA-256 `aa22833133b13f0a98ef8b667b9ce8c428530a4dfb3a95ee90cce15bed977edd`.
- `config/monitoring-config-20261204.tar.gz` - monitoring configs, 4,173 bytes, mode `600`,
  SHA-256 `8765391e35f9c6cb8d0f424753aa3c316025fae7cd3e82d3841a2fd3861b9734`.
- `postgres/pg_dumpall-preflight-20261204.sql.gz` - raw cluster dump, 52,775 bytes, mode `600`,
  SHA-256 `33f37259ee4cfc3f649d3a2ec7799afe2e5b7716035784e0f12a34751c55f231`.
- `postgres/pg_dumpall-preflight-20261204-restore-safe.sql.gz` - restore-tested dump,
  53,522 bytes, mode `600`,
  SHA-256 `243851990ba88c251dd985ed0e1503d9f2d14851e0680c92b360298e70532d16`.
- `volumes/crypto_pgdata-cold-20261204.tar.gz` - cold Postgres volume, 17,767,896 bytes,
  2,334 entries.
- `volumes/crypto-monitoring_prometheus_data-20261204.tar.gz` - 64,157,700 bytes, 101 entries.
- `volumes/crypto-monitoring_grafana_data-20261204.tar.gz` - 9,027,095 bytes, 46 entries.
- `volumes/crypto-monitoring_loki_data-20261204.tar.gz` - 7,041,261 bytes, 543 entries.
- `volumes/crypto-monitoring_alloy_data-20261204.tar.gz` - 86 bytes, 1 entry.
- `volumes/crypto-monitoring_metrics_token-20261204.tar.gz` - 188 bytes, 2 entries.
- `volumes/redis-anon-04564-20261204.tar.gz` - 225 bytes, 2 entries, empty Redis.

Every volume archive was verified with `gzip -t` and `tar -tzf`. Hashes and modes are recorded in
`BACKUP_MANIFEST.txt` and `volumes/volume-backup-verification.txt`.

The raw logical dump has one restore caveat: it contains
`GRANT pg_monitor TO spot_automation_monitor ... GRANTED BY crypto`, which a bootstrap superuser cannot
replay without the `ADMIN` option. The `-restore-safe` copy changes only that grantor clause and
was restored successfully into a fresh PostgreSQL container. Restore verification matched the live
counts exactly. Use the restore-safe dump for a disaster recovery restore.

## 6. Environment file locations

- Canonical runtime environment: `/home/isse/Projects/Somalia_Tech/7T_Systems/Spot_Automation/.env`
  (mode `600`; not modified during the migration).
- Template: `.env.example` in the same directory. Secrets are not committed or copied into this
  document.
- Frontend local-development template: `frontend/.env.example`; Docker builds and runs read the
  public frontend values from the root `.env`.
- The root `.env` still contains external `DATABASE_URL` and `TEMPORAL_ADDRESS` values. The
  `api` and `worker` services override `DATABASE_URL`, `REDIS_URL`, and `TEMPORAL_ADDRESS` in
  `docker-compose.yml` so they use the local `postgres`, `redis`, and `temporal` services.
- `POSTGRES_PASSWORD` is not set in `.env`; the Compose fallback password is still in use. Do not
  print it. Rotating it is a future approved change, not part of this migration.
- `POSTGRES_MONITOR_PASSWORD` is empty, which is why the postgres-exporter fails authentication.
  The `spot_automation_monitor` role exists and has `pg_monitor`. Setting the password and running
  `monitoring/postgres-exporter/init.sql` or `make monitoring-db-user` is a future approved fix.
- An unused `UPSTASH_REDIS_REST_URL` remains in `.env`; no backend or frontend code reads it.
  It was left in place because removing environment entries was not required for re-anchoring.

## 7. Restart and deployment procedures

Always run Compose from the canonical directory:

```bash
cd /home/isse/Projects/Somalia_Tech/7T_Systems/Spot_Automation
docker compose -p crypto ps
docker compose -p crypto ps -a   # includes the exited metrics-token-init
```

Normal restart without rebuilding:

```bash
docker compose -p crypto restart api worker frontend
```

Recreate containers after a config/label change without rebuilding or pulling:

```bash
docker compose -p crypto up -d --force-recreate --no-build --pull never
```

Intentional code deployment (rebuild is expected here, unlike this migration):

```bash
docker compose -p crypto up -d --build
docker compose -p crypto run --rm api alembic upgrade head
docker compose -p crypto ps
```

Rules for this project:

- Do not run Compose from `/home/isse/Projects/crypto`; that path is an empty inspection stub.
- Do not use a symlink from the legacy path as a substitute for the canonical workspace.
- `docker compose down` preserves named volumes. Never use `down -v` without explicit approval;
  it would remove the database and monitoring volumes and the anonymous Redis volume.
- The current restart policy is `no` on every container. The stack will not auto-start after a
  host reboot. Start it with the canonical `docker compose -p crypto up -d --no-build --pull never`
  command. Adding `restart: unless-stopped` is a future approved change.
- The monitoring volume `crypto-monitoring` warning is expected. Do not recreate or rename the
  volumes to remove it.
- Keep the backup directory and the original `crypto_pgdata` volume until the re-anchoring is
  formally accepted.

## 8. Validation results

Container state after migration:

- 16 long-running services were up.
- `crypto-metrics-token-init-1` exited `0` after writing the metrics token.
- Healthy healthchecks: `postgres`, `redis`, `api`, `frontend`, `prometheus`, `grafana`,
  `cadvisor`.
- Running without healthchecks: `temporal`, `temporal-ui`, `worker`, `loki`, `alloy`,
  `otel-collector`, `node-exporter`, `postgres-exporter`, `blackbox-exporter`.
- `postgres-exporter` is running but its database scrape is failing (pre-existing).

Path and configuration checks:

- Every container reports `project=crypto`, with `working_dir` and `config_files` under the
  canonical workspace.
- No container config, bind mount, Compose file, systemd unit, cron job, or operational script
  references `/home/isse/Projects/crypto`.
- Monitoring bind mounts resolve to the workspace `monitoring/` files.
- Application containers use named volumes and no host bind mounts.
- Image IDs are identical before and after; no image was rebuilt or pulled.
- `.env` SHA-256 is unchanged from the backup.
- The one-shot init container exited `0`.

Data checks:

- `trading_pairs=6`
- `alembic_version=0004_trading_lifecycle`
- `crypto` schema table count `29`
- Temporal namespaces `2`
- Temporal current executions `2` (internal scanners only)
- Temporal historical executions `26`
- Temporal schema table count `36`
- Temporal visibility table count `3`
- `spot_automation_monitor` membership in `pg_monitor` `1`
- Redis `DBSIZE 0`, `appendonly no`

Endpoint and service checks:

- API `GET /health` returned HTTP 200 with `{"success":true,...}`.
- Frontend `GET /` returned HTTP 200 and its container healthcheck is healthy.
- Temporal UI `GET /` returned HTTP 200.
- Prometheus `/-/healthy` returned healthy; Grafana `/api/health` reported `database: ok`;
  Loki `/ready` returned `ready`.
- Prometheus `up` targets are `1` for blackbox probes, cAdvisor, the API job, node-exporter,
  OTel, postgres-exporter HTTP, and Prometheus itself.
- `pg_up` for the postgres-exporter is `0` (pre-existing authentication failure).
- The OTel collector logs a warning that its `api:8000` Prometheus scrape fails; the API itself
  serves `GET /metrics` with HTTP 200.

Worker check:

- Process: `python -m app.infrastructure.temporal.worker`.
- Environment: address `temporal:7233`, namespace `default`, task queue `trading`.
- The worker has no stdout log lines. The pre-migration worker log was also empty; this is the
  existing behavior, not a migration regression.

Log review:

- No new critical application errors in the API, worker, frontend, PostgreSQL, Redis, Temporal,
  OTel, Alloy, or Prometheus logs.
- Pre-existing monitoring noise remains: postgres-exporter authentication failures,
  node-exporter duplicate `/run/user` filesystem metrics, cAdvisor missing DMI product name,
  Grafana optional provisioning-directory warnings and duplicate xychart registration, Loki
  startup `empty ring`, and Temporal startup `Frontend is not healthy yet` before it became ready.
- The pre-existing postgres-exporter and OTel issues were intentionally not fixed.

Other projects:

- `7t-shared-*` services remained healthy.
- `7si-*` and `memecoin-*` services remained up.
- A `trading-platform-worker-1` container was starting during the final check; it belongs to a
  different project and was not touched by this migration.
- The `crypto` networks contain only `crypto` containers.

Legacy build-artifact caveat:

- The prebuilt `crypto-frontend` image was built before the re-anchor, and the stale workspace
  `frontend/.next` build cache still embeds `/home/isse/Projects/crypto/frontend` in Next.js
  build metadata (`required-server-files.json`, trace files). This is build-time metadata, not a
  runtime mount, Compose setting, or operational script. The frontend runs from the image and
  serves HTTP 200. A future, explicitly approved frontend rebuild from the canonical workspace
  will remove the old build-time path. It was not rebuilt during this migration to avoid changing
  the frontend image.

## 9. Rollback

The full procedure is in
`/home/isse/backups/7t/spot-automation/2026-12-04-reanchor/ROLLBACK.md`.

- Rollback A is the normal deployment-only rollback: stop the re-anchored stack, extract the
  source archive into a temporary directory, and start with `-p crypto --no-build --pull never`
  using the existing named volumes.
- Rollback B restores PostgreSQL from the restore-safe logical dump into a new volume. This was
  tested before the migration and matched the live counts.
- Rollback C restores the cold PostgreSQL volume archive into a new volume; monitoring and Redis
  cold archives are also available.

The original `crypto_pgdata` volume was never removed. The application data rollback is assured by
the verified logical dump and the untouched original volume. The Redis data is empty. The
monitoring volumes are not required for application recovery.

## 10. Remaining risks and known limitations

- Postgres exporter authentication still fails (`pg_up=0`). The role `spot_automation_monitor` exists and
  has `pg_monitor`, but `POSTGRES_MONITOR_PASSWORD` is empty. Fix later with a secret and
  `make monitoring-db-user`.
- The OTel collector still logs a failed `api:8000` Prometheus scrape even though the API serves
  `/metrics` with HTTP 200. This was pre-existing; investigate the receiver configuration later.
- The OTel collector's previous running configuration could not be read directly from the
  distroless container and its bind source was missing. The workspace
  `monitoring/opentelemetry/config.yml` is now the canonical file and the container was recreated
  from it, but the old file could not be independently hash-verified. The OTel scrape warning
  remains.
- No container has a restart policy. The stack will not auto-start after a host reboot.
- The Redis volume is anonymous. It was reused and is empty, but `down -v` or a future recreate
  could orphan or replace it. Define a named Redis volume in a future approved change.
- The Compose fallback PostgreSQL password remains in use because `POSTGRES_PASSWORD` is not set
  in `.env`. Rotate it in a future approved change and update dependent services.
- The monitoring volumes carry the older `crypto-monitoring` project label. Their explicit names
  preserve the data; the Compose warning is cosmetic. Do not recreate them to remove the warning.
- The `frontend/.next` build cache and the prebuilt frontend image still contain the old build-time
  path as described above. This does not affect runtime, but a future frontend rebuild is needed
  to remove it completely.
- The `7T_Shared_Infrastructure/projects/spot-automation/README.md` shared-infrastructure integration
  proposal remains blocked and was not applied. This re-anchoring keeps Spot Automation self-contained.
- The API report `trading_configured: false` is expected while external provider credentials are
  empty. The database still has 6 trading pairs; no trading code or configuration was changed.
- Backups are local to this host. An off-host copy is recommended before relying on them for
  disaster recovery.
- The workspace is not a Git repository. The source archive is the available source backup;
  initialize version control in a future approved change.

## 11. Recommendations for the 7T architecture

- Keep one independent Compose deployment per project. Do not combine unrelated projects into one
  giant Compose stack.
- Keep shared infrastructure in the separate `7T_Shared_Infrastructure` layer. A project moves to
  shared Postgres, Redis, or Temporal only through its own approved migration; this re-anchor did
  not do that.
- Standardize on a canonical project path and document it in the project README. A consistent
  layout for 10-20 projects will make backups, runbooks, and incident response predictable.
- Standardize a backup directory pattern such as
  `/home/isse/backups/7t/<project>/<date>-<reason>/`, with a manifest, a tested logical restore,
  cold volume archives, and a rollback document.
- Put each project under Git, tag the pre-migration state, and never commit `.env` secrets.
- Prefer named volumes for every stateful service, including Redis. Add restart policies,
  healthchecks, and secret management in deliberate, approved changes.
- Fix monitoring exporter authentication with a secret, and make OTel scrape configuration part of
  the monitored, version-controlled project configuration.
- Keep the current `crypto` Compose name until a deliberate volume/network rename migration is
  approved. A future `spot-automation` rename must preserve or migrate the existing volumes and must
  include a verified rollback.

## 12. Evidence index

Under `/home/isse/backups/7t/spot-automation/2026-12-04-reanchor`:

- `BACKUP_MANIFEST.txt` - backup hashes, modes, verification results, cold volume archives.
- `MAINTENANCE_NOTICE.txt` - short maintenance window notice.
- `ROLLBACK.md` - rollback procedures.
- `source/`, `config/`, `postgres/`, `volumes/` - backups.
- `docker/pre-stop-ps.txt`, `docker/pre-stop-compose-ps.txt` - pre-migration state.
- `docker/post-reanchor-compose-ps.txt`, `docker/post-reanchor-labels.txt`,
  `docker/post-reanchor-mounts.txt`, `docker/post-reanchor-images.txt`,
  `docker/post-reanchor-restart-policies.txt` - post-migration state.
- `docker/non-crypto-containers.txt` - other projects at validation time.
- `docker/post-reanchor-networks.txt` - network membership.
- `docker/legacy-stub.txt`, `docker/legacy-references-post.txt` - legacy-path evidence.
- `config/workspace-hashes-post.txt` - `.env` and Compose hashes after migration.
- `logs/pre/`, `logs/post/` - container logs.
- `logs/post-critical-grep.txt`, `logs/post-error-counts.txt` - log review.
- `logs/prometheus-up-targets.txt` - Prometheus target state.
- `volumes/volume-backup-verification.txt` - cold volume hashes and archive checks.

Key commands used:

```bash
docker compose -p crypto stop -t 60
docker compose -p crypto up -d --force-recreate --no-build --pull never
docker compose -p crypto ps
docker exec crypto-postgres-1 psql -U crypto -d crypto -tAc 'select count(*) from trading_pairs;'
docker exec crypto-postgres-1 psql -U crypto -d crypto -tAc 'select version_num from alembic_version;'
docker exec crypto-temporal-1 tctl --address temporal:7233 namespace list
curl -fsS http://localhost:8000/health
curl -fsS -o /dev/null -w '%{http_code}' http://localhost:3000/
curl -fsS http://localhost:9090/-/healthy
curl -fsS http://localhost:3001/api/health
curl -fsS http://localhost:3100/ready
```
