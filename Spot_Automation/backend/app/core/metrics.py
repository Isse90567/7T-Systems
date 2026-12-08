import functools
import time
from collections.abc import Awaitable, Callable
from typing import Any, TypeVar, cast

from prometheus_client import REGISTRY, Counter, Gauge, Histogram
from temporalio import activity

registry = REGISTRY

F = TypeVar("F", bound=Callable[..., Awaitable[Any]])

MARKET_DATA_LATENCY = Histogram(
    "market_data_provider_latency_seconds", "Market data provider latency", ["provider"]
)
MARKET_DATA_REQUESTS = Counter(
    "market_data_requests_total", "Market data provider requests", ["provider"]
)
MARKET_DATA_ERRORS = Counter(
    "market_data_errors_total", "Market data provider errors", ["provider", "reason"]
)
MARKET_DATA_CANDLES = Counter(
    "market_data_candles_total", "Market data candles accepted", ["symbol", "timeframe"]
)
MARKET_DATA_REJECTED = Counter(
    "market_data_candles_rejected_total", "Market data candles rejected", ["symbol", "timeframe"]
)
MARKET_DATA_STATUS = Gauge(
    "market_data_sync_status", "Market data synchronization status", ["symbol", "timeframe"]
)
MARKET_DATA_RATE_LIMITS = Counter(
    "market_data_rate_limit_events_total", "Market data rate-limit events", ["provider"]
)
MARKET_DATA_COLLECTION_DURATION = Histogram(
    "market_data_collection_duration_seconds", "Market data collection duration", ["symbol"]
)
MARKET_DATA_LATEST_CANDLE_AGE = Gauge(
    "market_data_latest_candle_age_seconds", "Latest candle age", ["symbol", "timeframe"]
)
MARKET_DATA_MISSING = Counter(
    "market_data_missing_candles_total", "Missing market data candles", ["symbol", "timeframe"]
)
MARKET_DATA_INVALID = Counter(
    "market_data_invalid_candles_total", "Invalid market data candles", ["symbol", "timeframe"]
)
MARKET_DATA_PROVIDER_AVAILABLE = Gauge(
    "market_data_provider_available", "Market data provider availability", ["provider"]
)

TRADING_ACTIVITY_RESULTS = Counter(
    "trading_activity_results_total", "Trading activity results", ["activity", "status"]
)
TRADING_ACTIVITY_ATTEMPTS = Counter(
    "trading_activity_attempts_total", "Trading activity attempts", ["activity", "attempt"]
)
TRADING_WORKFLOW_RUNS = Counter(
    "trading_workflow_runs_total", "Trading workflow runs by final status", ["status"]
)
TRADING_WORKFLOW_DURATION = Histogram(
    "trading_workflow_duration_seconds", "Trading workflow duration", ["status"]
)
TRADING_STAGE_DURATION = Histogram(
    "trading_stage_duration_seconds", "Trading workflow stage duration", ["stage"]
)
TRADING_DECISIONS = Counter(
    "trading_decisions_total", "Trading decisions by outcome", ["decision"]
)
TRADING_EXECUTIONS = Counter(
    "trading_executions_total", "Trade executions by status", ["status"]
)
TRADING_POSITIONS = Counter(
    "trading_positions_total", "Positions opened by symbol", ["symbol"]
)
TRADING_SAFETY_ISSUES = Counter(
    "trading_safety_issues_total", "Trading safety issues by kind", ["kind"]
)
TRADING_RECONCILIATIONS = Counter(
    "trading_reconciliations_total", "Position reconciliations by result", ["result"]
)
TRADING_WORKER_AVAILABLE = Gauge("trading_worker_available", "Trading worker availability")
TRADING_QUEUE_BACKLOG = Gauge("trading_queue_backlog", "Trading task queue backlog")


def record_workflow_run(status: str, duration_seconds: float) -> None:
    TRADING_WORKFLOW_RUNS.labels(status).inc()
    TRADING_WORKFLOW_DURATION.labels(status).observe(duration_seconds)


def record_stage_duration(stage: str, duration_seconds: float) -> None:
    TRADING_STAGE_DURATION.labels(stage).observe(duration_seconds)


def record_decision(decision: str) -> None:
    TRADING_DECISIONS.labels(str(decision)).inc()


def record_execution(status: str) -> None:
    TRADING_EXECUTIONS.labels(str(status)).inc()


def record_position(symbol: str) -> None:
    TRADING_POSITIONS.labels(symbol).inc()


def record_safety_issue(kind: str) -> None:
    TRADING_SAFETY_ISSUES.labels(kind).inc()


def record_reconciliation(result: str) -> None:
    TRADING_RECONCILIATIONS.labels(str(result)).inc()


def track_activity(name: str) -> Callable[[F], F]:
    def decorator(func: F) -> F:
        @functools.wraps(func)
        async def wrapper(*args: Any, **kwargs: Any) -> Any:
            attempt = 1
            if activity.in_activity():
                attempt = activity.info().attempt
            TRADING_ACTIVITY_ATTEMPTS.labels(name, str(attempt)).inc()
            status = "SUCCESS"
            started = time.monotonic()
            try:
                return await func(*args, **kwargs)
            except Exception:
                status = "FAILURE"
                raise
            finally:
                TRADING_ACTIVITY_RESULTS.labels(name, status).inc()
                record_stage_duration(name, time.monotonic() - started)

        return cast(F, wrapper)

    return decorator
