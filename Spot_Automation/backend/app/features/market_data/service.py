import logging
import threading
import time
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import NAMESPACE_URL, uuid5

from sqlalchemy.orm import Session

from app.core.config import Settings, parse_csv, parse_symbol_map
from app.core.metrics import (
    MARKET_DATA_CANDLES,
    MARKET_DATA_COLLECTION_DURATION,
    MARKET_DATA_ERRORS,
    MARKET_DATA_INVALID,
    MARKET_DATA_LATENCY,
    MARKET_DATA_LATEST_CANDLE_AGE,
    MARKET_DATA_MISSING,
    MARKET_DATA_PROVIDER_AVAILABLE,
    MARKET_DATA_RATE_LIMITS,
    MARKET_DATA_REJECTED,
    MARKET_DATA_REQUESTS,
    MARKET_DATA_STATUS,
)
from app.features.market_data import repositories
from app.features.market_data.providers import build_provider
from app.features.market_data.types import MarketCandle, MarketDataProvider
from app.features.market_data.validation import INTERVAL_MINUTES, validate_market_candles
from app.infrastructure.coinmarketcap.errors import MarketDataProviderError

logger = logging.getLogger(__name__)
_lock = threading.Lock()
_requests: list[float] = []


@dataclass
class SyncResult:
    symbol: str
    timeframes: dict[str, dict[str, Any]] = field(default_factory=dict)

    @property
    def data_ready(self) -> bool:
        return bool(
            self.timeframes
            and all(item.get("status") == "READY" for item in self.timeframes.values())
        )

    def as_dict(self) -> dict[str, Any]:
        return {
            "symbol": self.symbol,
            "data_ready": self.data_ready,
            "statuses": self.timeframes,
        }


def _log(message: str, **context: Any) -> None:
    logger.info(message, extra={"context": context})


def _wait_for_slot(settings: Settings) -> None:
    limit = max(1, settings.market_data_api_requests_per_minute)
    minimum_interval = 60.0 / limit
    while True:
        with _lock:
            now = time.monotonic()
            _requests[:] = [value for value in _requests if now - value < 60.0]
            if len(_requests) < limit:
                _requests.append(now)
                return
            delay = max(0.01, minimum_interval - (now - _requests[0]))
        time.sleep(delay)


def _is_retryable(error: Exception) -> bool:
    message = str(error).lower()
    if "unsupported" in message or "not configured" in message:
        return False
    return True


def _fetch_with_retry(
    provider: MarketDataProvider,
    symbol: str,
    timeframe: str,
    count: int,
    settings: Settings,
    now: datetime,
) -> list[MarketCandle]:
    attempts = max(1, settings.market_data_retry_max_attempts)
    for attempt in range(1, attempts + 1):
        _wait_for_slot(settings)
        started = time.monotonic()
        try:
            candles = provider.fetch_ohlcv(symbol, timeframe, count)
            MARKET_DATA_LATENCY.labels(provider.name).observe(time.monotonic() - started)
            MARKET_DATA_REQUESTS.labels(provider.name).inc()
            MARKET_DATA_PROVIDER_AVAILABLE.labels(provider.name).set(1)
            return candles
        except MarketDataProviderError as exc:
            MARKET_DATA_REQUESTS.labels(provider.name).inc()
            MARKET_DATA_ERRORS.labels(provider.name, "provider_error").inc()
            MARKET_DATA_PROVIDER_AVAILABLE.labels(provider.name).set(0)
            message = str(exc)
            if "rate limit" in message.lower():
                MARKET_DATA_RATE_LIMITS.labels(provider.name).inc()
            _log(
                "Market data provider request failed",
                symbol=symbol,
                timeframe=timeframe,
                provider=provider.name,
                attempt=attempt,
                error=message,
            )
            if attempt == attempts or not _is_retryable(exc):
                raise
            delay = settings.market_data_retry_initial_seconds * (2 ** (attempt - 1))
            time.sleep(delay)
    raise MarketDataProviderError("Market data provider request failed.")


def _classify_status(
    accepted: list[MarketCandle],
    rejected: list[str],
    required_count: int,
    now: datetime,
) -> str:
    reasons = " ".join(rejected).lower()
    if not accepted:
        return "STALE" if "stale" in reasons else "INVALID"
    if "stale" in reasons or "gap" in reasons or "missing" in reasons:
        return "STALE" if "stale" in reasons else "INCOMPLETE"
    if "invalid" in reasons or "duplicate" in reasons or "non-finite" in reasons:
        return "INCOMPLETE"
    if len(accepted) < required_count:
        return "INCOMPLETE"
    latest_close = max(candle.close_time for candle in accepted)
    interval_age = (now - latest_close).total_seconds()
    if interval_age < 0:
        return "INVALID"
    return "READY"


def sync_pair(
    db: Session,
    symbol: str,
    settings: Settings,
    provider: MarketDataProvider | None = None,
    now: datetime | None = None,
) -> SyncResult:
    reference = now or datetime.now(UTC)
    active_provider = provider or build_provider(settings.market_data_provider)
    pair = repositories.get_pair(db, symbol)
    if pair is None or pair.trading_status != "ACTIVE":
        statuses = {
            timeframe: {"status": "UNAVAILABLE", "error": "Pair is not active."}
            for timeframe in parse_csv(settings.market_data_timeframes)
        }
        return SyncResult(symbol, statuses)

    configured_map = parse_symbol_map(settings.market_data_symbol_map)
    if symbol not in configured_map:
        statuses = {
            timeframe: {"status": "UNAVAILABLE", "error": "Pair mapping is missing."}
            for timeframe in parse_csv(settings.market_data_timeframes)
        }
        return SyncResult(symbol, statuses)

    result = SyncResult(symbol)
    for timeframe in parse_csv(settings.market_data_timeframes):
        started = time.monotonic()
        repositories.save_status(db, symbol, timeframe, "INITIALIZING")
        latest_open = repositories.get_latest_open_time(db, symbol, timeframe)
        interval = timedelta(minutes=INTERVAL_MINUTES[timeframe])
        count = settings.market_data_lookback
        if latest_open is not None:
            elapsed = max(0, int((reference - latest_open) / interval))
            count = min(count, max(2, elapsed + 1))
        try:
            fetched = _fetch_with_retry(
                active_provider,
                symbol,
                timeframe,
                count,
                settings,
                reference,
            )
        except MarketDataProviderError as exc:
            repositories.save_status(db, symbol, timeframe, "UNAVAILABLE", error=str(exc))
            result.timeframes[timeframe] = {"status": "UNAVAILABLE", "error": str(exc)}
            _log(
                "Market data collection unavailable",
                symbol=symbol,
                timeframe=timeframe,
                error=str(exc),
            )
            continue

        accepted, rejected = validate_market_candles(
            fetched,
            timeframe,
            reference,
            settings.market_data_freshness_stale_intervals,
        )
        status = _classify_status(accepted, rejected, 1, reference)
        if status != "READY":
            repositories.save_status(
                db,
                symbol,
                timeframe,
                "RECOVERING" if status == "INCOMPLETE" else status,
                accepted[-1] if accepted else None,
                len(accepted),
                "; ".join(rejected) or None,
            )
        inserted, updated, conflicts = repositories.upsert_candles(db, accepted)
        stored_count = len(
            repositories.get_candles(db, symbol, timeframe, settings.market_data_lookback)
        )
        if status == "READY" and stored_count < settings.market_data_lookback:
            status = "INCOMPLETE"
            repositories.save_status(
                db,
                symbol,
                timeframe,
                "RECOVERING",
                accepted[-1],
                stored_count,
                "Insufficient historical candles.",
            )
        if status == "READY":
            repositories.save_status(
                db, symbol, timeframe, "READY", accepted[-1], stored_count
            )
        duration = time.monotonic() - started
        MARKET_DATA_COLLECTION_DURATION.labels(symbol).observe(duration)
        MARKET_DATA_CANDLES.labels(symbol, timeframe).inc(inserted)
        MARKET_DATA_REJECTED.labels(symbol, timeframe).inc(len(rejected))
        if "missing" in " ".join(rejected).lower():
            MARKET_DATA_MISSING.labels(symbol, timeframe).inc(len(rejected))
        if status in {"INVALID", "STALE"}:
            MARKET_DATA_INVALID.labels(symbol, timeframe).inc(len(rejected))
        age = (reference - accepted[-1].close_time).total_seconds() if accepted else 0.0
        MARKET_DATA_LATEST_CANDLE_AGE.labels(symbol, timeframe).set(max(0.0, age))
        MARKET_DATA_STATUS.labels(symbol, timeframe).set(1 if status == "READY" else 0)
        result.timeframes[timeframe] = {
            "status": status,
            "fetched": len(fetched),
            "accepted": len(accepted),
            "rejected": len(rejected),
            "inserted": inserted,
            "updated": updated,
            "conflicts": conflicts,
            "latest_candle": accepted[-1].close_time.isoformat() if accepted else None,
            "errors": rejected,
        }
        _log(
            "Market data collection completed",
            symbol=symbol,
            timeframe=timeframe,
            status=status,
            fetched=len(fetched),
            accepted=len(accepted),
            rejected=len(rejected),
            inserted=inserted,
            updated=updated,
            conflicts=len(conflicts),
            provider=active_provider.name,
            duration_seconds=round(duration, 4),
        )
    return result


def get_snapshot(
    db: Session, symbol: str, settings: Settings
) -> dict[str, Any]:
    timeframes = parse_csv(settings.market_data_timeframes)
    candles: dict[str, list[MarketCandle]] = {}
    statuses: dict[str, str] = {}
    details: dict[str, Any] = {}
    for timeframe in timeframes:
        statuses[timeframe] = repositories.get_status(db, symbol, timeframe)
        candles[timeframe] = repositories.get_candles(
            db, symbol, timeframe, settings.market_data_lookback
        )
        sorted_candles = sorted(candles[timeframe], key=lambda candle: candle.open_time)
        candles[timeframe] = sorted_candles
        details[timeframe] = {
            "count": len(sorted_candles),
            "start": sorted_candles[0].open_time.isoformat() if sorted_candles else None,
            "end": sorted_candles[-1].close_time.isoformat() if sorted_candles else None,
            "provider": sorted_candles[-1].provider if sorted_candles else None,
        }
    ready = all(status == "READY" for status in statuses.values()) and all(candles.values())
    identity = "|".join(
        f"{timeframe}:{statuses[timeframe]}:{details[timeframe]['end']}" for timeframe in timeframes
    )
    return {
        "symbol": symbol,
        "snapshot_id": str(uuid5(NAMESPACE_URL, f"snapshot:{symbol}:{identity}")),
        "data_ready": ready,
        "data_status": statuses,
        "candle_details": details,
        "candles": candles,
    }
