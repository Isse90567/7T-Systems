# 7T Systems

7T Systems is a multi-product trading platform built by **7T — Somalia Tech**. It combines a Binance Spot trading automation product, a Binance Alpha discovery and Solana DEX execution product, a shared account and subscription platform, and a central product portal.

The repository is an umbrella workspace. Each application is independently deployable with its own Docker Compose project, environment file, database configuration, and runtime workers. There is no root-level Compose file.

---

## Table of Contents

- [Overview](#overview)
- [Core Products](#core-products)
- [Key Features](#key-features)
- [Architecture](#architecture)
- [Tech Stack](#tech-stack)
- [Trading Workflows](#trading-workflows)
- [Project Structure](#project-structure)
- [Installation and Setup](#installation-and-setup)
- [Environment Configuration](#environment-configuration)
- [Running the Services](#running-the-services)
- [Testing](#testing)
- [Security and Risk Disclaimer](#security-and-risk-disclaimer)
- [Project Status](#project-status)
- [License](#license)
- [Acknowledgments](#acknowledgments)

---

## Overview

7T Systems is organized around two trading products that share one identity and subscription layer:

- **Spot Automation** automates cryptocurrency spot trading on Binance. Market data is sourced from CoinMarketCap, trade decisions are evaluated by a multi-timeframe strategy engine, and execution uses Binance Spot orders with exchange-side OCO protection.
- **DEX Trading** discovers Binance Alpha tokens, evaluates them against configurable safety and liquidity rules, and prepares Solana DEX swaps through Binance Web3 for user approval and wallet signing.
- **7T Core Services** provides shared authentication, profiles, product catalog, payments, subscriptions, and entitlements.
- **7T Central Frontend** is the account and product portal for the 7T suite.
- **7T Shared Infrastructure** provides optional self-hosted PostgreSQL, Redis with project ACL isolation, and Temporal.

PostgreSQL is configured as Neon in the product environment templates. Redis and Temporal can run as shared self-hosted containers or be replaced with managed services.

All products are built as modular monoliths with feature-based backend packages and separate Next.js frontends.

---

## Core Products

### Spot Trading Automation

Spot Automation is an automated Binance Spot trading system with a FastAPI backend, Temporal orchestration, a Next.js dashboard, and a Docker-based observability stack.

**What it does**

- Fetches market data for a configurable symbol list from CoinMarketCap.
- Validates and stores candles across multiple timeframes.
- Produces structured market analysis using EMA, RSI, market structure, support, resistance, and pattern signals.
- Generates, ranks, and filters trade decisions under configurable risk limits.
- Validates Binance symbol filters, balances, and executable prices before execution.
- Places Spot entry orders and exchange-side OCO protection, then monitors the position lifecycle.
- Supports manual automation start/stop, per-cycle monitoring, notifications, exchange account management, and admin views.

**Default trading universe**

`BTCUSDT`, `ETHUSDT`, `BNBUSDT`, `SOLUSDT`, `XRPUSDT`, `HYPEUSDT`, `LINKUSDT`, `LTCUSDT`, `TRXUSDT`

**Safety posture**

Live trading is **disabled by default**. The application refuses to start with `LIVE_TRADING_ENABLED=true` unless `LIVE_TRADING_VERIFIED=true` is also set. The required protection method is exchange-side OCO. When live trading is disabled, execution records a `SKIPPED_LIVE_DISABLED` outcome instead of placing orders.

### DEX Trading

DEX Trading is a Binance Alpha discovery and Solana DEX execution system with a FastAPI backend, Temporal workflows, background workers, and a Next.js frontend.

**What it does**

- Discovers Binance Alpha tokens through REST polling and an optional WebSocket stream.
- Deduplicates discovery events with Redis and publishes normalized events for evaluation.
- Evaluates tokens against liquidity, volume, holder concentration, developer holdings, price-change, and manipulation heuristics.
- Persists evaluations, findings, and execution records in PostgreSQL.
- Prepares Solana swap transactions through Binance Web3.
- Requires the user to approve and sign the prepared transaction in their wallet before broadcast.
- Tracks broadcast transactions through a Temporal monitoring workflow.
- Exposes wallet connection, trading status, execution history, discovery, dashboard, notification, and WebSocket endpoints.

**Safety posture**

Live trading is **disabled by default**. The backend stores an unsigned prepared transaction and an approval window; it does not store wallet private keys. Execution requires wallet connection and an explicit approval token. Subscription enforcement can be enabled with `REQUIRE_SUBSCRIPTION=true`.

---

## Key Features

### Spot Automation

- Configurable market data symbols, timeframes, lookback, freshness, retry, and rate limits.
- Provider abstraction with CoinMarketCap as the configured market data provider.
- Multi-timeframe market analysis and weighted signal scoring.
- Strategy, decision, and execution rule versioning.
- Risk controls for per-trade risk, aggregate open risk, open positions, entry deviation, stop-loss buffer, minimum risk/reward, and minimum notional.
- Binance account connection testing, credential encryption, and exchange-side OCO protection.
- Temporal workflows for trading cycles and long-running position lifecycles.
- Retry policies on activities, stop signals, per-pair failure isolation, and overlap prevention.
- Notifications, subscriptions, user administration, and trading eligibility checks.
- Prometheus metrics, structured logging, Sentry integration, and Grafana dashboards.

### DEX Trading

- Binance Alpha REST reconciliation and WebSocket discovery with reconnect behavior.
- Redis-based event deduplication and pub/sub for realtime updates.
- Rule-based token evaluation with persisted findings and rule versioning.
- Configurable liquidity, volume, holder, developer, and price-change thresholds.
- Wallet challenge/authentication and signed, expiring approval tokens.
- Manual approval flow for prepared swaps.
- Transaction monitoring with bounded retry and timeout behavior.
- REST API plus WebSocket notifications.
- Subscription gating through Core Services.

### Shared Platform

- Single Supabase identity across products.
- Shared profiles, roles, subscriptions, entitlements, and product catalog.
- BSC USDT payment submission and verification.
- Compatibility APIs for existing product subscriptions.
- Central portal for products, subscriptions, profile, and settings.
- Redis ACL isolation by project key prefix.
- Temporal namespaces per product.
- Optional shared PostgreSQL for Temporal persistence and project onboarding.
- Cloud migration guidance for Upstash Redis and Temporal Cloud.

---

## Architecture

```mermaid
flowchart LR
  U[Web users]

  subgraph Frontends
    SF[Spot frontend Next.js :3000]
    DF[DEX frontend Next.js :3003]
    CF[7T Central Next.js :3004]
  end

  subgraph Application
    SA[Spot API :8000]
    SW[Spot Temporal worker]
    DA[DEX API :8001]
    DW[DEX discovery and Temporal workers]
    CS[Core Services API :8100]
  end

  subgraph Shared[Shared infrastructure 7t_shared_core]
    R[(Redis)]
    T[(Temporal)]
    SP[(Shared PostgreSQL)]
  end

  subgraph Data
    SN[(Neon Spot_Automation)]
    DN[(Neon DEX_Trading)]
  end

  subgraph External
    CMC[CoinMarketCap API]
    BS[Binance Spot API]
    BA[Binance Alpha API and WebSocket]
    BW[Binance Web3 API]
    SOL[Solana RPC]
    BSC[BSC RPC and USDT]
  end

  U --> SF
  U --> DF
  U --> CF

  SF --> SA
  DF --> DA
  CF --> CS

  SA --> SN
  SA --> R
  SA --> T
  SA --> CS
  SW --> T
  SA --> CMC
  SA --> BS

  DA --> DN
  DA --> R
  DA --> T
  DA --> CS
  DA --> BW
  DA --> SOL
  DW --> T
  DW --> BA
  DW --> SOL

  CS --> SN
  CS --> BSC

  T --> SP
```

### Service boundaries

- **Spot API and worker** are separate containers sharing the Spot database, Redis, and Temporal.
- **DEX API, discovery worker, and Temporal worker** are separate containers. The `migrate` service applies Alembic migrations before the API and Temporal worker start.
- **Core Services** owns shared identity, catalog, payments, subscriptions, and entitlements. It runs against the Spot Automation Neon database; no third database is created.
- **Central Frontend** talks to Core Services and is attached only to the shared Docker network.
- **Shared PostgreSQL** stores Temporal persistence and the optional shared project registry. Product databases in this repository are configured as Neon URLs.

### Runtime ports

| Service | Local URL | Container port | Notes |
|---|---:|---:|---|
| Spot frontend | http://localhost:3000 | 3000 | Next.js development server in Docker |
| Spot API | http://localhost:8000 | 8000 | Swagger at `/docs` |
| Spot Temporal worker | - | - | No inbound port |
| DEX frontend | http://localhost:3003 | 3000 | Production Next.js standalone build |
| DEX API | http://localhost:8001 | 8000 | Swagger at `/docs` |
| Core Services API | http://localhost:8100 | 8100 | Swagger at `/docs` |
| Central frontend | http://localhost:3004 | 3000 | Production Next.js standalone build |
| Shared Redis | 127.0.0.1:56379 | 6379 | Project ACL users |
| Shared Temporal | 127.0.0.1:57233 | 7233 | gRPC endpoint |
| Temporal UI | http://127.0.0.1:58234 | 8080 | Shared Temporal UI |
| Shared PostgreSQL | 127.0.0.1:55432 | 5432 | Temporal and registry |
| Prometheus | http://127.0.0.1:9090 | 9090 | Also published on 9091 |
| Grafana | http://127.0.0.1:3001 and 3002 | 3000 | Admin password from env |
| Loki | http://127.0.0.1:3100 | 3100 | Log aggregation |
| OpenTelemetry Collector | http://127.0.0.1:8889 | 8889 | OTLP HTTP receiver |
| Node Exporter | http://127.0.0.1:9100 | 9100 | Host metrics |
| cAdvisor | http://127.0.0.1:8081 | 8080 | Container metrics |
| PostgreSQL Exporter | http://127.0.0.1:9187 | 9187 | Neon exporter DSN |
| Blackbox Exporter | http://127.0.0.1:9115 | 9115 | Endpoint probing |

---

## Tech Stack

| Layer | Technologies |
|---|---|
| Backend | Python 3.12+, FastAPI, Uvicorn, Pydantic v2, pydantic-settings |
| Data | PostgreSQL, SQLAlchemy 2, Alembic, psycopg 3, Redis |
| Orchestration | Temporal, Temporal workers, retry policies, long-running workflows |
| Authentication | Supabase Auth, JWT validation, JWKS, PyJWT |
| Security | Fernet credential encryption, wallet challenge and approval tokens |
| Market and chains | CoinMarketCap Data API, Binance Spot API, Binance Alpha API and WebSocket, Binance Web3 API, Solana JSON-RPC, BSC RPC |
| Frontend | Next.js 15, React 19, TypeScript, Tailwind CSS, TanStack Query, Zustand, Supabase JS, Sentry, Solana Web3.js |
| Observability | Prometheus, Grafana, Loki, Grafana Alloy, OpenTelemetry Collector, node-exporter, cAdvisor, blackbox-exporter, postgres-exporter |
| Delivery | Docker, Docker Compose v2, Make, GitHub Actions template |
| Quality | pytest, ruff, mypy, ESLint, TypeScript checks |

---

## Trading Workflows

### Spot trading cycle

1. A user starts automation manually or through the automation API.
2. `TradingWorkflow` creates a trading cycle and iterates the configured symbols.
3. For each symbol, the worker fetches market data and verifies freshness and readiness.
4. Market analysis produces a structured multi-timeframe view.
5. The strategy and decision engine produces a decision per symbol.
6. Qualified decisions are ranked and filtered against risk, balance, exposure, position, and pending-order limits.
7. Execution validates Binance filters and prices, places the entry order, and records the result.
8. After a confirmed fill, a long-running `PositionLifecycleWorkflow` is started.

Activities use a maximum of three attempts with a two-second initial retry interval and a five-minute start-to-close timeout. Per-pair failures are isolated so one symbol does not stop the cycle.

### Spot position lifecycle

1. Place and verify exchange-side OCO protection.
2. Periodically reconcile the position with Binance.
3. Continue until the position is closed or requires reconciliation.
4. On a stop request, close the position and verify protective-order cleanup.

### DEX discovery and evaluation

1. The discovery worker polls Binance Alpha and optionally maintains a WebSocket connection.
2. Events are normalized, deduplicated in Redis, and published for downstream processing.
3. The discovery worker evaluates candidates through the filtering service using the configured rule set.
4. Rules evaluate liquidity, volume, liquidity-to-market-cap ratio, holders, top-holder concentration, developer holdings, price change, and manipulation signals.
5. The evaluation and findings are persisted with the active rule version.
6. Qualified tokens create execution records for enabled trading accounts and start `TradeExecutionWorkflow`.

The Temporal worker registers `TokenEvaluationWorkflow`, `TradeExecutionWorkflow`, and `TransactionMonitorWorkflow` alongside the filtering, execution-preparation, and transaction-verification activities.

### DEX execution and approval

1. The execution workflow checks wallet readiness, subscription state, and live-trading configuration.
2. The backend requests a quote and swap preparation from Binance Web3.
3. The server stores the unsigned transaction and moves the execution to `AWAITING_SIGNATURE`.
4. The user reviews and signs the transaction in their wallet.
5. The signed transaction and approval token are submitted to the API.
6. The backend broadcasts the signed transaction and records the attempt.
7. `TransactionMonitorWorkflow` checks transaction status with bounded exponential backoff and a fifteen-minute deadline.

The backend does not store wallet private keys.

---

## Project Structure

```text
7T_Systems/
├── Spot_Automation/
│   ├── backend/
│   │   ├── app/
│   │   │   ├── core/                  # settings, auth, errors, metrics, logging, encryption
│   │   │   ├── features/              # auth, users, trading, automation, exchanges,
│   │   │   │                          # subscriptions, notifications, admin
│   │   │   ├── infrastructure/        # Binance, CoinMarketCap, Temporal, Redis, Core client
│   │   │   └── main.py
│   │   ├── alembic/                   # migrations through 0004_trading_lifecycle
│   │   ├── tests/
│   │   └── pyproject.toml
│   ├── frontend/                      # Next.js application
│   ├── monitoring/                    # Prometheus, Grafana, Loki, Alloy, OTel configs
│   ├── docker-compose.yml
│   ├── docker-compose.monitoring.yml
│   ├── Makefile
│   └── README.md
├── DEX_Trading/
│   ├── backend/
│   │   ├── app/
│   │   │   ├── core/                  # settings, auth, Redis, responses, observability
│   │   │   ├── features/              # discovery, filtering, trading, monitoring
│   │   │   ├── infrastructure/        # Binance Alpha, Binance Web3, Solana, Core client
│   │   │   ├── workers/               # discovery and Temporal workers
│   │   │   └── main.py
│   │   ├── alembic/                   # 0001_initial
│   │   └── tests/
│   ├── frontend/                      # Next.js application
│   └── docker-compose.yml
├── 7T_Core_Services/
│   ├── backend/
│   │   ├── app/
│   │   │   ├── features/              # authentication, users, catalog, payments,
│   │   │   │                          # subscriptions, entitlements, admin
│   │   │   └── main.py
│   │   └── Dockerfile
│   ├── scripts/                       # data and subscription migration helpers
│   ├── .env.example
│   └── docker-compose.yml
├── 7T_Central_Frontend/
│   ├── frontend/                      # Next.js account and product portal
│   └── docker-compose.yml
├── 7T_Shared_Infrastructure/
│   ├── compose/
│   │   ├── docker-compose.shared.yml  # PostgreSQL, Redis, Temporal, Temporal UI
│   │   ├── postgres-init/
│   │   └── redis/                     # ACL entrypoint and Redis config
│   ├── env/                           # shared and project environment templates
│   ├── scripts/                       # onboarding, provision, backup, restore, validation
│   ├── templates/                     # CI, Docker, and caching templates
│   └── CLOUD_MIGRATION.md
├── backups/
├── 7T_Shared_Infrastructure_Documentation.md
├── DEX_Trading.md
└── Re-Design & Re-Update.md
```

---

## Installation and Setup

### Prerequisites

- Docker Engine or Docker Desktop with Compose v2
- Python 3.12+ for local backend development
- Node.js 20.19+ for local frontend development
- A Neon PostgreSQL database for Spot and DEX
- A Supabase project for authentication
- API credentials for the integrations you intend to run

You can start the applications without external provider keys, but trading remains disabled until the relevant credentials and safety flags are configured.

> **Important:** this repository has no root `docker-compose.yml`. Run `docker compose` from the directory of the application you want to start, or pass the Compose file explicitly with `-f`. Running `docker compose up` from the repository root will fail with `no configuration file provided`.

### 1. Start shared infrastructure

Redis and Temporal must be reachable before the Spot and DEX workers start. The shared stack also provides an optional PostgreSQL instance for Temporal persistence and project onboarding.

```bash
cd 7T_Shared_Infrastructure
cp env/shared.env.example env/shared/.env
# Edit env/shared/.env and set strong passwords.
docker compose --env-file env/shared/.env -f compose/docker-compose.shared.yml up -d
```

This creates the external Docker network `7t_shared_core` and starts:

- `shared-postgres` on `127.0.0.1:55432`
- `shared-redis` on `127.0.0.1:56379`
- `shared-temporal` on `127.0.0.1:57233`
- `shared-temporal-ui` on `127.0.0.1:58234`

To provision a project database, role, and Temporal namespace, add `PROJECT_ID`, `PROJECT_DB_PASSWORD`, and `PROJECT_REDIS_PASSWORD` to the shared environment, then run:

```bash
bash scripts/onboard-project.sh env/shared/.env
```

Redis project users are declared in `REDIS_PROJECT_USERS` as semicolon-separated `id:password:key_prefix` entries. Restart `shared-redis` after adding a user.

The current Spot and DEX environment templates point to Neon, so shared PostgreSQL onboarding is optional unless you choose to use the shared database for product data.

### 2. Configure and start Core Services

Core Services validates Supabase tokens and owns shared profiles, catalog, payments, subscriptions, and entitlements. It uses the Spot Automation Neon database.

```bash
cd 7T_Core_Services
cp .env.example .env
# Set DATABASE_URL, DATABASE_DIRECT_URL, Supabase values, and BSC payment values.
docker compose up -d --build
```

At startup, the service creates missing tables and seeds the product catalog. It does not run an Alembic migration chain.

Health check:

```bash
curl http://localhost:8100/health
```

### 3. Configure and start Spot Automation

```bash
cd Spot_Automation
cp .env.example .env
# Set Neon URLs, Supabase values, Redis and Temporal values,
# CoinMarketCap and Binance credentials, encryption key, and metrics token.
docker compose up -d --build
docker compose run --rm api alembic upgrade head
docker compose ps
```

This starts the API, Temporal worker, frontend, and the full monitoring stack. The monitoring stack requires `METRICS_TOKEN`, `GRAFANA_ADMIN_PASSWORD`, and `SHARED_DB_DSN` to be set.

For local frontend development outside Docker:

```bash
cd Spot_Automation/frontend
cp .env.example .env.local
npm install
npm run dev
```

Docker reads frontend public variables from `Spot_Automation/.env`.

### 4. Configure and start DEX Trading

```bash
cd DEX_Trading
cp .env.example .env
# Set Neon URLs, Supabase values, Binance Web3 credentials, Solana RPC,
# wallet and approval secrets, Redis URL, and Temporal address.
docker compose up -d --build
docker compose ps
```

The `migrate` service runs `alembic upgrade head` automatically before the API and both workers start.

For Docker, keep `REDIS_URL_DOCKER` and `TEMPORAL_ADDRESS_DOCKER` pointed at the shared containers. For local backend development, use the host-facing `REDIS_URL` and `TEMPORAL_ADDRESS`.

For local frontend development, create `DEX_Trading/frontend/.env.local` with the DEX public variables from `DEX_Trading/.env.example`:

```bash
cd DEX_Trading/frontend
npm install
npm run dev
```

The DEX frontend development server runs on port `3001`. The Dockerized production build is published on port `3003`. Set `CORS_ALLOW_ORIGINS` to match the origin you actually use.

### 5. Configure and start the Central Frontend

```bash
cd 7T_Central_Frontend
# Provide NEXT_PUBLIC_SUPABASE_URL, NEXT_PUBLIC_SUPABASE_ANON_KEY,
# and NEXT_PUBLIC_CORE_API_URL through a local .env file.
docker compose up -d --build
```

The template is `frontend/.env.example`. The central portal is published on port `3004`.

### Startup order

1. Shared infrastructure
2. Core Services
3. Spot Automation and DEX Trading
4. Central Frontend

Core Services can start without Redis or Temporal. Spot and DEX workers need Redis and Temporal. The central portal needs Core Services for account, catalog, and subscription data.

---

## Environment Configuration

Environment templates are committed as `.env.example`. Real `.env` files are local configuration and must never be committed.

### Spot Automation

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | Neon pooled SQLAlchemy URL for runtime |
| `DATABASE_DIRECT_URL` | Neon direct URL used by Alembic |
| `REDIS_URL` | `redis://` or `rediss://` Redis URL |
| `REDIS_KEY_PREFIX` | Spot key prefix, default `spot_automation:` |
| `TEMPORAL_ADDRESS` | Temporal gRPC address |
| `TEMPORAL_NAMESPACE` | Default `spot-automation` |
| `TEMPORAL_TASK_QUEUE` | Default `spot-automation-trading` |
| `TEMPORAL_API_KEY`, `TEMPORAL_TLS` | Temporal Cloud authentication |
| `SUPABASE_URL`, `SUPABASE_ANON_KEY` | Supabase project configuration |
| `SUPABASE_JWKS_URL`, `SUPABASE_JWT_SECRET`, `JWT_ALGORITHM` | JWT validation |
| `ENCRYPTION_KEY` | Fernet key for exchange credential encryption |
| `MARKET_DATA_PROVIDER` | Market data provider, default `coinmarketcap` |
| `MARKET_DATA_SYMBOLS` | Comma-separated Binance symbols |
| `MARKET_DATA_TIMEFRAMES` | Default `4h,1h,15m,5m` |
| `MARKET_DATA_LOOKBACK` | Candle lookback, default `200` |
| `LIVE_TRADING_ENABLED` | Must remain `false` until verification |
| `LIVE_TRADING_VERIFIED` | Must be `true` before live trading can start |
| `PROTECTION_METHOD` | Only `EXCHANGE_OCO` is accepted |
| `RISK_PER_TRADE_PCT`, `MAX_OPEN_RISK_PCT` | Risk limits |
| `MAX_OPEN_POSITIONS`, `MAX_ENTRY_DEVIATION_PCT` | Position and entry limits |
| `MIN_RISK_REWARD`, `MIN_TRADE_NOTIONAL_USDT` | Trade quality limits |
| `COINMARKETCAP_API_KEY`, `COINMARKETCAP_BASE_URL` | Market data access |
| `BINANCE_API_KEY`, `BINANCE_API_SECRET`, `BINANCE_BASE_URL` | Binance execution |
| `BINANCE_USE_TESTNET` | Use Binance testnet endpoints |
| `BSC_RPC_URL`, `BSC_USDT_CONTRACT`, `BSC_RECEIVING_ADDRESS` | BSC payment verification |
| `CORE_SERVICES_URL` | Core Services base URL |
| `CORS_ALLOW_ORIGINS` | Exact allowed frontend origins |
| `METRICS_TOKEN` | Bearer or `X-Metrics-Token` value for `/metrics` |
| `SENTRY_BACKEND_DSN`, `SENTRY_ENVIRONMENT` | Backend error monitoring |
| `GRAFANA_ADMIN_PASSWORD`, `SHARED_DB_DSN` | Monitoring stack |

### DEX Trading

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | Neon pooled SQLAlchemy URL for runtime |
| `DATABASE_DIRECT_URL` | Neon direct URL used by Alembic |
| `REDIS_URL` | Host-facing Redis URL for local runs |
| `REDIS_URL_DOCKER` | Redis URL injected inside Docker containers |
| `REDIS_KEY_PREFIX` | DEX key prefix, default `dex_trading:` |
| `DISCOVERY_DEDUP_TTL_SECONDS` | Discovery deduplication window |
| `TEMPORAL_ADDRESS` | Host-facing Temporal address |
| `TEMPORAL_ADDRESS_DOCKER` | Temporal address injected inside Docker |
| `TEMPORAL_NAMESPACE` | Default `dex-trading` |
| `TEMPORAL_TASK_QUEUE` | Default `dex-trading` |
| `TEMPORAL_API_KEY`, `TEMPORAL_TLS` | Temporal Cloud authentication |
| `SUPABASE_URL`, `SUPABASE_ANON_KEY` | Supabase project configuration |
| `SUPABASE_JWKS_URL`, `SUPABASE_JWT_SECRET`, `JWT_ALGORITHM` | JWT validation |
| `DEV_AUTH_TOKEN`, `DEV_AUTH_USER_ID` | Local development authentication |
| `BINANCE_ALPHA_BASE_URL`, `BINANCE_ALPHA_WS_URL` | Alpha discovery endpoints |
| `BINANCE_WEB3_API_KEY`, `BINANCE_WEB3_API_SECRET` | Binance Web3 quote, swap, and broadcast |
| `SOLANA_RPC_URL`, `SOLANA_CHAIN_ID` | Solana execution network |
| `WALLET_AUTH_SECRET`, `APPROVAL_SECRET` | Wallet challenge and approval token signing |
| `LIVE_TRADING_ENABLED` | Live execution switch, default `false` |
| `REQUIRE_SUBSCRIPTION` | Enforce subscription checks |
| `BUY_AMOUNT_SOL`, `MAX_SLIPPAGE_PERCENT`, `MAX_PRICE_IMPACT_PERCENT` | Execution limits |
| `MIN_LIQUIDITY_USD`, `MIN_VOLUME_24H_USD`, `MIN_HOLDERS` | Token filter thresholds |
| `MAX_TOP_HOLDER_PCT`, `MAX_TOP10_HOLDER_PCT`, `MAX_DEV_HOLDER_PCT` | Concentration limits |
| `MAX_PRICE_CHANGE_24H_PCT` | Price-change guardrail |
| `CORE_SERVICES_URL` | Core Services base URL |
| `CORS_ALLOW_ORIGINS` | Exact allowed frontend origins |
| `METRICS_TOKEN` | Bearer token for `/metrics` |
| `SENTRY_DSN`, `SENTRY_ENVIRONMENT` | Error monitoring |

### Core Services

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | Spot Automation Neon pooled URL |
| `DATABASE_DIRECT_URL` | Spot Automation Neon direct URL |
| `SUPABASE_URL`, `SUPABASE_ANON_KEY` | Supabase project configuration |
| `SUPABASE_JWKS_URL`, `SUPABASE_JWT_SECRET`, `JWT_ALGORITHM` | JWT validation |
| `BSC_RPC_URL`, `BSC_USDT_CONTRACT`, `BSC_RECEIVING_ADDRESS` | Payment verification |
| `BSC_CONFIRMATIONS` | Required BSC confirmations |
| `CORS_ALLOW_ORIGINS` | Allowed frontend origins |
| `SENTRY_BACKEND_DSN`, `SENTRY_ENVIRONMENT` | Error monitoring |

### Frontend variables

All frontends use `NEXT_PUBLIC_` variables that are embedded at build time.

| Variable | Used by |
|---|---|
| `NEXT_PUBLIC_API_URL` | Spot and DEX API base URL |
| `NEXT_PUBLIC_WS_URL` | DEX WebSocket URL |
| `NEXT_PUBLIC_SUPABASE_URL` | All frontends |
| `NEXT_PUBLIC_SUPABASE_ANON_KEY` | All frontends |
| `NEXT_PUBLIC_CORE_API_URL` | Central frontend |
| `NEXT_PUBLIC_SENTRY_DSN` | Spot and DEX Sentry |
| `SENTRY_AUTH_TOKEN` | Spot source-map upload in CI |

Rebuild a frontend container after changing a `NEXT_PUBLIC_` value.

---

## Running the Services

### Database migrations

Spot:

```bash
cd Spot_Automation
docker compose run --rm api alembic upgrade head
```

DEX:

```bash
cd DEX_Trading
docker compose up -d --build
```

DEX migrations are applied by the one-shot `migrate` service.

Core Services:

```bash
cd 7T_Core_Services
docker compose up -d --build
```

Core Services creates its tables at startup and seeds the product catalog. There is no Alembic chain in this service.

Alembic in Spot and DEX uses `DATABASE_DIRECT_URL` when it is set, falling back to `DATABASE_URL`. Keep both Neon URLs configured: pooled for application traffic, direct for migrations.

### Useful commands

Spot:

```bash
cd Spot_Automation
make up
make migrate
make ps
docker compose logs -f frontend api worker
docker compose restart api worker
docker compose down
```

DEX:

```bash
cd DEX_Trading
docker compose logs -f api temporal-worker discovery-worker frontend
docker compose restart api temporal-worker discovery-worker
docker compose down
```

Core Services:

```bash
cd 7T_Core_Services
docker compose logs -f core-services
docker compose down
```

### API documentation

FastAPI exposes interactive documentation for each backend:

- Spot: http://localhost:8000/docs
- DEX: http://localhost:8001/docs
- Core Services: http://localhost:8100/docs

### Health and readiness

| Service | Endpoint |
|---|---|
| Spot API | `GET /health` |
| DEX API | `GET /health`, `GET /ready` |
| Core Services | `GET /health` |

`/metrics` is protected when `METRICS_TOKEN` is configured. Spot accepts `X-Metrics-Token` or a bearer token. DEX requires a bearer token.

---

## Testing

Run each backend test suite from its own backend directory.

Spot:

```bash
cd Spot_Automation/backend
python -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
pytest -q
```

Current local suite: **91 passed**.

DEX:

```bash
cd DEX_Trading/backend
python -m venv .venv
source .venv/bin/activate
pip install -e '.[dev]'
pytest -q
```

Current local suite: **14 passed**.

Core Services does not include an automated test suite in this repository.

Static and frontend checks:

```bash
cd Spot_Automation
make check
```

This runs Spot backend tests, ruff, mypy, frontend lint, and frontend type checks. The same checks can be run directly:

```bash
cd Spot_Automation/backend
ruff check .
mypy app

cd ../frontend
npm run lint
npm run typecheck
```

DEX checks:

```bash
cd DEX_Trading/backend
ruff check .
mypy app

cd ../frontend
npm run lint
npm run typecheck
```

Tests use mocked provider and exchange interactions. Live CoinMarketCap, Binance, Binance Web3, Solana, Temporal, PostgreSQL, Redis, and Supabase connectivity is not exercised by the unit suite.

---

## Security and Risk Disclaimer

This software can place real trades and interact with real wallets and blockchain networks.

- Live trading is disabled by default in both products.
- Spot refuses to enable live trading unless exchange-side OCO protection is explicitly marked as verified.
- DEX requires wallet connection and per-transaction user approval. The backend does not store wallet private keys.
- Spot encrypts exchange API credentials with Fernet using `ENCRYPTION_KEY`. Losing or rotating this key without a migration makes stored credentials unreadable.
- JWT validation, Supabase JWKS, wallet challenge secrets, approval secrets, and metrics tokens must be configured with strong values.
- `.env` files, private keys, API secrets, JWKS secrets, and encryption keys must never be committed.
- CORS must use exact origins when credentialed requests are enabled. Do not use wildcards.
- Monitoring endpoints are bound to localhost in the provided Compose files. Restrict network access in production.

**Risk notice:** automated trading is experimental and can lose money. Market data can be delayed or wrong, exchange and chain APIs can fail, orders can partially fill, liquidity can disappear, and smart contracts can be malicious. The token filters in DEX Trading are heuristics, not guarantees. Nothing in this repository or its documentation is financial, investment, or legal advice. Use testnets and small amounts first. You are responsible for compliance with the laws and exchange terms that apply to you.

---

## Project Status

| Component | Status |
|---|---|
| Spot Automation backend | Stages 1–7 implemented; local tests and static checks passing |
| Spot Automation frontend | Implemented dashboard, trading, automation, exchanges, subscriptions, notifications, users, admin, auth, and marketing pages |
| Spot Automation monitoring | Prometheus, Grafana, Loki, Alloy, OpenTelemetry, node, container, PostgreSQL, and blackbox exporters configured |
| DEX Trading backend | Discovery, filtering, wallet approval, execution preparation, transaction monitoring, and Temporal workers implemented |
| DEX Trading frontend | Implemented dashboard, discovery, trading bot, wallet, purchased, notifications, and login pages |
| Core Services | Authentication, users, catalog, payments, subscriptions, entitlements, and compatibility routes implemented |
| Central Frontend | Account portal, product catalog, subscriptions, profile, settings, auth, about, help, and social pages implemented |
| Shared Infrastructure | PostgreSQL, Redis ACL, Temporal, onboarding, backup, restore, isolation validation, and cloud migration guide implemented |
| Live integrations | Not verified end to end in this repository |

### Verification boundaries

The following require live credentials and environment checks before production use:

- CoinMarketCap market data fetches and symbol mapping
- Binance Spot connectivity, permissions, executable prices, and OCO behavior on testnet
- Binance Alpha REST and WebSocket discovery
- Binance Web3 quote, swap preparation, and broadcast
- Solana RPC transaction confirmation and monitoring
- Temporal connectivity, namespaces, and end-to-end workflow execution
- Neon PostgreSQL connectivity, migrations, and round-trip persistence
- Shared Redis connectivity and ACL isolation in the target environment
- Supabase dashboard Site URL and redirect URL configuration
- Sentry and Grafana alert delivery

Spot live trading remains blocked until exchange-side protection is verified on Binance testnet. No real orders are authorized by the default configuration.

---

## License

No `LICENSE` file is currently included at the repository root. Without a license, the code is not granted for redistribution or reuse by default.

Add a root `LICENSE` file before publishing or distributing the repository, and update this section with the chosen license.

---

## Acknowledgments

- **7T — Somalia Tech** for product direction, design, and engineering.
- The open-source maintainers of FastAPI, SQLAlchemy, Alembic, Temporal, Redis, Next.js, React, Tailwind CSS, Supabase, Prometheus, Grafana, Loki, OpenTelemetry, and Docker.
- CoinMarketCap, Binance, Solana, and BSC for the market data and execution interfaces used by the platform.

Product and company names are used for identification only. No affiliation or endorsement is implied.
