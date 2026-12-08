# Cloud Infrastructure Migration (Upstash Redis + Temporal Cloud)

Self-hosted Redis (`7t-shared-redis`) and Temporal (`7t-shared-temporal`, `7t-shared-temporal-ui`)
remain the defaults until the cloud values below are set **and verified**. No application code
change is required: both backends already use `redis.from_url(...)` and pass `api_key`/`tls` to
`temporalio.client.Client.connect(...)`.

## 1. Upstash Redis

Both products use the **same Upstash instance** with separate key prefixes. Copy the **TLS**
endpoint (`rediss://...`); do not use the REST URL.

Set per service:

| Service | Variable | Value |
|---|---|---|
| Spot | `REDIS_URL` | `rediss://default:<UPSTASH_PASSWORD>@<endpoint>.upstash.io:6379/0` |
| Spot | `REDIS_KEY_PREFIX` | `spot_automation:` |
| DEX | `REDIS_URL` | `rediss://default:<UPSTASH_PASSWORD>@<endpoint>.upstash.io:6379/0` |
| DEX | `REDIS_URL_DOCKER` | `rediss://default:<UPSTASH_PASSWORD>@<endpoint>.upstash.io:6379/0` |
| DEX | `REDIS_KEY_PREFIX` | `dex_trading:` |

Notes:
- DEX `docker-compose.yml` maps `REDIS_URL` from `REDIS_URL_DOCKER` inside containers, so set the
  `_DOCKER` variable. Spot uses `env_file: .env`, so set `REDIS_URL` directly.
- `rediss://` enables TLS automatically through `redis.from_url`. No CA file needed.
- Never share a prefix: Spot uses `spot_automation:`, DEX uses `dex_trading:`.
- `REDIS_SOCKET_CONNECT_TIMEOUT_SECONDS` and `REDIS_SOCKET_TIMEOUT_SECONDS` default to `2.0`.
- DEX dedup keys expire after `DISCOVERY_DEDUP_TTL_SECONDS` (default `604800`, 7 days).
- `UPSTASH_REDIS_REST_URL` is **not** used by the workers; ignore it unless you add a REST client.
- Leave `REDIS_URL` self-hosted until the TLS endpoint is verified; no application code change is
  required to switch.

## 2. Temporal Cloud

Create a namespace per product (namespaces/task queues: `spot-automation`, `dex-trading`). Generate
an API key scoped to the namespace.

Set per service:

| Service | Variable | Value |
|---|---|---|
| Spot | `TEMPORAL_ADDRESS` | `<namespace>.<account>.tmprl.cloud:7233` |
| Spot | `TEMPORAL_NAMESPACE` | `<namespace>.<account>` |
| Spot | `TEMPORAL_TASK_QUEUE` | `spot-automation-trading` |
| Spot | `TEMPORAL_API_KEY` | `<cloud API key>` |
| Spot | `TEMPORAL_TLS` | `true` |
| DEX | `TEMPORAL_ADDRESS_DOCKER` | `<namespace>.<account>.tmprl.cloud:7233` |
| DEX | `TEMPORAL_NAMESPACE` | `<namespace>.<account>` |
| DEX | `TEMPORAL_TASK_QUEUE` | `dex-trading` |
| DEX | `TEMPORAL_API_KEY` | `<cloud API key>` |
| DEX | `TEMPORAL_TLS` | `true` |

`Client.connect` automatically creates `TLSConfig()` when `TEMPORAL_TLS=true` **or**
`TEMPORAL_API_KEY` is set. Keep both for clarity.

## 3. Apply and verify

```bash
# Spot
cd Spot_Automation && docker compose up -d api worker

# DEX
cd DEX_Trading && docker compose up -d api temporal-worker discovery-worker

# Health
curl -sS -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8000/health
curl -sS -o /dev/null -w '%{http_code}\n' http://127.0.0.1:8001/health

# Worker logs must show a successful Temporal connection (no connection refused / TLS errors)
docker logs --tail 30 spot-automation-worker-1
docker logs --tail 30 dex-trading-temporal-worker-1
```

Confirm a workflow starts and is visible in Temporal Cloud, and that Redis writes/reads succeed
(e.g. trigger one trading cycle and check the worker logs).

## 4. Retire self-hosted only after verification

Do **not** remove these until the checks above pass with cloud credentials:

```bash
# Only after cloud is verified:
cd 7T_Shared_Infrastructure/compose
docker compose -f docker-compose.shared.yml stop 7t-shared-redis 7t-shared-temporal 7t-shared-temporal-ui
```

## Environment variables introduced

`TEMPORAL_API_KEY` and `TEMPORAL_TLS` were already read by both services and are now documented in
each `.env.example`. Only values must be supplied by the owner.
