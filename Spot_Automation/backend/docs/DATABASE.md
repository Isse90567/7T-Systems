# Database schema reference

Migrations live in `backend/alembic/versions`. `0001_initial` creates the base schema; `0002_trading_reliability` adds idempotency keys, pair-result persistence, decision-input snapshots, and cycle identity fields.

## Trading

- `trading_pairs`: configured symbols. Unique `symbol`.
- `workflow_runs`: one row per `(user_id, symbol, Temporal run_id)`. The Temporal `run_id` identifies the whole cycle; a cycle still creates one row per symbol.
- `market_analysis_results`: analysis per workflow run, symbol, timeframe. Unique `(workflow_run_id, symbol, timeframe)`. `decision_inputs` stores the analysis snapshot used by the decision activity.
- `trading_decisions`: BUY/NO_TRADE decisions. Unique `signal_id`; NO_TRADE signal ids are derived from `(symbol, run_id)` so retries do not duplicate rows.
- `trade_executions`: execution attempts. Unique `decision_id`; writes are upserts.
- `trade_orders`: Binance order state. Unique `execution_id`; writes are upserts. `binance_order_id` is indexed.
- `open_positions`: positions linked to executions. Unique `execution_id`; writes are upserts.

## Automation

- `automation_instances`: one row per user. Stores automation status, schedule id, workflow id, and cycle timestamps.
- `automation_cycles`: one row per Temporal run. Unique `(workflow_id, run_id)`, with `user_id` for direct ownership checks. Statuses: `RUNNING`, `COMPLETED`, `COMPLETED_WITH_ERRORS`, `FAILED`, `CANCELLED`, `SKIPPED`.
- `automation_cycle_pairs`: one row per symbol per cycle. Unique `(cycle_id, symbol)`. Stores decision, signal id, execution result JSON, and errors.

## Notifications

- `notifications`: in-app notifications. Unique `(user_id, notification_type, related_id)` prevents duplicate decision/execution/cycle notifications on activity retries.

## Exchange credentials

- `exchange_providers`, `exchange_accounts`, `exchange_api_credentials`, `exchange_connection_logs`: per-user Binance connections. API keys and secrets are encrypted at rest and only decrypted inside backend activities/services.

## Reliability notes

- All activity database writes are idempotent; retries update existing rows instead of inserting duplicates.
- Migration `0002` deduplicates legacy analysis, order, and position rows before adding unique constraints. The downgrade cannot restore removed duplicates.
- Stale `RUNNING` cycles older than two hours are reconciled to `FAILED` when the next cycle starts.
