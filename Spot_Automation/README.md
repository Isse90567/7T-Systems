# Spot Automation

FastAPI backend, Temporal worker, Next.js frontend, and Docker-based monitoring.

## Canonical deployment

Deploy only from this directory: `/home/isse/Projects/Somalia_Tech/7T_Systems/Spot_Automation`.
The Compose project name is `spot-automation`. PostgreSQL is hosted on Neon; Redis and Temporal
are shared containers on the external `7t_shared_core` network.

## Requirements

- Docker Desktop or Docker Engine with Compose v2
- Python 3.12+ and Node.js 20.19+ only for local checks
- `make` is optional; direct Docker/npm commands are included below

## 1. Configure environment

```bash
cp .env.example .env
```

Fill in the values you need in `.env`. The app can start with empty external-service keys, but trading stays disabled until CoinMarketCap, Binance, Supabase JWT, and encryption values are set.

For local frontend development without Docker, also copy `frontend/.env.example` to `frontend/.env.local`. Docker reads frontend public variables from the root `.env`.

Set `NEXT_PUBLIC_SENTRY_DSN` in the root `.env` for frontend error monitoring. Set `SENTRY_BACKEND_DSN` in the root `.env` for backend error monitoring.

`CORS_ALLOW_ORIGINS` is a comma-separated list of allowed frontend origins. It defaults to `http://localhost:3000,http://127.0.0.1:3000` for local development. Add the exact production frontend origin before deployment. Do not use a wildcard when credentialed requests are enabled.

## 2. Start everything

```bash
docker compose up -d --build
docker compose run --rm api alembic upgrade head
docker compose ps
```

This starts the frontend, API, Temporal worker, and the full monitoring stack. PostgreSQL is Neon; Redis and Temporal are the shared services.

With `make`:

```bash
make up
make migrate
make ps
```

Services:

- Frontend: http://localhost:3000
- API: http://localhost:8000
- Health: http://localhost:8000/health
- Temporal UI: http://127.0.0.1:58234
- Shared Redis: `127.0.0.1:56379` (application containers use `shared-redis:6379`)
- Shared Temporal: `127.0.0.1:57233` (application containers use `shared-temporal:7233`)

## 3. Monitoring

Prometheus and Grafana are included in the same stack. The PostgreSQL exporter uses the Neon
`SHARED_DB_DSN` from `.env`; no local PostgreSQL role setup is needed.

Monitoring URLs:

- Prometheus: http://127.0.0.1:9090 and http://127.0.0.1:9091
- Grafana: http://127.0.0.1:3001 and http://127.0.0.1:3002 (default user `admin`, password from `GRAFANA_ADMIN_PASSWORD`)
- Loki: http://127.0.0.1:3100
- OpenTelemetry Collector: http://127.0.0.1:8889
- Node Exporter: http://127.0.0.1:9100
- cAdvisor: http://127.0.0.1:8081
- PostgreSQL Exporter: http://127.0.0.1:9187
- Blackbox Exporter: http://127.0.0.1:9115

## 4. Checks

With `make`:

```bash
make check
```

Direct commands:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
pytest -q
ruff check .
mypy app
cd ../frontend
npm run lint
npm run typecheck
```

## Common commands

```bash
docker compose logs -f frontend api worker
docker compose restart api worker
docker compose down
```

`docker compose down` preserves named volumes; add `-v` only if you want to delete database and monitoring data.

## Sentry

- Backend reads `SENTRY_BACKEND_DSN`, `SENTRY_ENVIRONMENT`, and optional `SENTRY_TRACES_SAMPLE_RATE` from the root `.env`.
- Frontend reads `NEXT_PUBLIC_SENTRY_DSN` from the root `.env` when running in Docker.
- For local frontend checks, `NODE_ENV` selects `development` or `production`.
- For readable production stack traces, set `SENTRY_AUTH_TOKEN` in CI so Next.js can upload source maps.
