import asyncio
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from typing import Any

import pytest
from redis.exceptions import ConnectionError as RedisConnectionError

from app.core.config import Settings
from app.features.trading.activities import trade_decision as decision_activity
from app.features.trading.strategy.types import Candle, SymbolFilters
from app.infrastructure.cache.redis_cache import RedisCache

NOW = datetime(2026, 1, 1, tzinfo=UTC)
TIMEFRAMES = {"4h": 240, "1h": 60, "15m": 15, "5m": 5}
FILTERS = SymbolFilters(0.01, 0.001, 0.01, 10)


def _candles() -> dict[str, list[Candle]]:
    result: dict[str, list[Candle]] = {}
    for timeframe, minutes in TIMEFRAMES.items():
        step = timedelta(minutes=minutes)
        result[timeframe] = [
            Candle(NOW + step * index, 99.0, 101.0, 98.0, 100.0, 1.0) for index in range(40)
        ]
    return result


def _run_decide_trade(monkeypatch: pytest.MonkeyPatch, fake_cache: Any) -> tuple[dict, list[str]]:
    calls: list[str] = []

    def fake_fallback(session: Any, symbol: str, settings: Any) -> dict[str, list[Candle]]:
        calls.append("database")
        return _candles()

    monkeypatch.setattr(decision_activity, "RedisCache", lambda value: fake_cache)
    monkeypatch.setattr(decision_activity, "_load_snapshot_candles", fake_fallback)
    monkeypatch.setattr(
        decision_activity,
        "SessionLocal",
        lambda: SimpleNamespace(close=lambda: None),
    )
    monkeypatch.setattr(
        decision_activity,
        "get_user_binance_client",
        lambda session, user_id: SimpleNamespace(
            ask_price=lambda symbol: 101.0,
            exchange_info=lambda symbol: FILTERS,
        ),
    )
    monkeypatch.setattr(
        decision_activity,
        "save_decision",
        lambda session, run_id, user_id, decision: SimpleNamespace(id="decision-1"),
    )
    monkeypatch.setattr(decision_activity, "get_settings", lambda: Settings())

    payload = {
        "user_id": "user-1",
        "run_id": "run-1",
        "symbol": "BTCUSDT",
        "candles_ref": "ref",
    }
    return asyncio.run(decision_activity.decide_trade(payload)), calls


class _MissCache:
    def get(self, key: str) -> None:
        return None


class _BrokenCache:
    def get(self, key: str) -> None:
        raise RedisConnectionError("redis unavailable")


def test_decide_trade_recovers_from_cache_miss(monkeypatch: pytest.MonkeyPatch) -> None:
    result, calls = _run_decide_trade(monkeypatch, _MissCache())
    assert calls == ["database"]
    assert result["decision_id"] == "decision-1"


def test_decide_trade_recovers_from_cache_exception(monkeypatch: pytest.MonkeyPatch) -> None:
    result, calls = _run_decide_trade(monkeypatch, _BrokenCache())
    assert calls == ["database"]
    assert result["decision_id"] == "decision-1"


def test_redis_cache_connection_failure_is_non_fatal() -> None:
    cache = RedisCache(
        Settings(
            redis_url="redis://127.0.0.1:1/0",
            redis_socket_connect_timeout_seconds=0.1,
            redis_socket_timeout_seconds=0.1,
        )
    )
    assert cache.get("missing") is None
    assert cache.set("key", {"value": 1}, "ohlcv_run") is False
