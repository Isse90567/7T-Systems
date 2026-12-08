import asyncio
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from typing import Any
from unittest.mock import MagicMock

import httpx
import pytest

from app.core.config import Settings
from app.features.market_analysis.service import analyze_snapshot
from app.features.market_data import service as market_data_service
from app.features.market_data.types import MarketCandle
from app.features.market_data.validation import validate_market_candles
from app.features.trading.strategy.decision import SetupInput, evaluate_setup
from app.features.trading.strategy.errors import RejectedSetup
from app.features.trading.strategy.risk import CostEstimate, position_quantity
from app.features.trading.strategy.types import SymbolFilters
from app.features.trading.workflows import trading_workflow as workflow_module
from app.features.trading.workflows.inputs import TradingWorkflowInput
from app.features.trading.workflows.trading_workflow import TradingWorkflow
from app.infrastructure.binance.client import BinanceClient
from app.infrastructure.binance.errors import ExchangeError
from app.infrastructure.coinmarketcap.errors import MarketDataProviderError


def test_exchange_error_carries_binance_code(monkeypatch: pytest.MonkeyPatch) -> None:
    request = httpx.Request("GET", "https://example.test/api/v3/order")
    response = httpx.Response(
        400,
        json={"code": -2013, "msg": "Order does not exist."},
        request=request,
    )
    monkeypatch.setattr(
        httpx,
        "request",
        lambda *args, **kwargs: (_ for _ in ()).throw(
            httpx.HTTPStatusError("bad request", request=request, response=response)
        ),
    )
    client = BinanceClient(Settings(binance_api_key="key", binance_api_secret="secret"))
    with pytest.raises(ExchangeError) as error:
        client.order_status("BTCUSDT", "client-id")
    assert error.value.code == -2013
    assert "Order does not exist." in str(error.value)


def test_order_status_uses_client_order_id_without_order_id(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = BinanceClient(Settings(binance_api_key="key", binance_api_secret="secret"))
    calls: list[dict] = []
    monkeypatch.setattr(
        client,
        "_request",
        lambda method, path, params=None, signed=False: calls.append(dict(params or {})),
    )
    client.order_status("BTCUSDT", "client-id")
    assert calls == [{"symbol": "BTCUSDT", "origClientOrderId": "client-id"}]
    client.order_status("BTCUSDT", "", order_id=42)
    assert calls[-1] == {"symbol": "BTCUSDT", "orderId": 42}


def test_account_equity_converts_non_stable_balances(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = BinanceClient(Settings(binance_api_key="key", binance_api_secret="secret"))

    def fake_request(method: str, path: str, params=None, signed=False):
        if path == "/api/v3/account":
            return {
                "balances": [
                    {"asset": "USDT", "free": "100", "locked": "20"},
                    {"asset": "BTC", "free": "0.1", "locked": "0"},
                    {"asset": "DOGE", "free": "10", "locked": "0"},
                ]
            }
        return [
            {"symbol": "BTCUSDT", "price": "50000"},
        ]

    monkeypatch.setattr(client, "_request", fake_request)
    assert client.account_equity_usdt() == pytest.approx(5120)


def test_position_quantity_enforces_half_percent_net_risk() -> None:
    filters = SymbolFilters(tick_size=0.01, step_size=0.001, min_price=0.01, min_notional=10)
    costs = CostEstimate(0.001, 0.001, 0.0005, 0.0005)
    quantity = position_quantity(10000, 100, 95, costs, filters)
    net_loss = 100 * 1.0015 - 95 * 0.9985
    assert quantity > 0
    assert quantity * net_loss <= 50 + 1e-6
    with pytest.raises(RejectedSetup):
        position_quantity(10000, 100, 95, None, filters)


def test_no_trade_signal_id_is_stable_for_run() -> None:
    filters = SymbolFilters(0.01, 0.001, 0.01, 10)
    costs = CostEstimate(0.001, 0.001, 0.0005, 0.0005)
    first = evaluate_setup(
        SetupInput(
            "BTCUSDT",
            [],
            [],
            [],
            [],
            100,
            filters,
            costs,
            now=datetime.now(UTC),
            run_id="r1",
        )
    )
    second = evaluate_setup(
        SetupInput(
            "BTCUSDT",
            [],
            [],
            [],
            [],
            100,
            filters,
            costs,
            now=datetime.now(UTC),
            run_id="r1",
        )
    )
    assert first.decision == "NOT_QUALIFIED"
    assert first.signal_id == second.signal_id


def test_market_candles_are_validated_before_storage() -> None:
    start = datetime(2020, 1, 1, tzinfo=UTC)
    stale = [
        MarketCandle(
            symbol="BTCUSDT",
            timeframe="5m",
            open_time=start + timedelta(minutes=5 * index),
            close_time=start + timedelta(minutes=5 * (index + 1)),
            open=100,
            high=101,
            low=99,
            close=100,
            volume=1,
            provider="coinmarketcap",
            provider_market_id="BTC",
            retrieved_at=start + timedelta(days=1),
        )
        for index in range(200)
    ]
    accepted, rejected = validate_market_candles(
        stale, "5m", datetime(2020, 1, 2, tzinfo=UTC), stale_intervals=3
    )
    assert accepted == []
    assert any("stale" in reason for reason in rejected)

    invalid = [
        MarketCandle(
            symbol="BTCUSDT",
            timeframe="5m",
            open_time=start,
            close_time=start + timedelta(minutes=5),
            open=100,
            high=99,
            low=99,
            close=100,
            volume=1,
            provider="coinmarketcap",
            provider_market_id="BTC",
            retrieved_at=start,
        )
    ]
    accepted, rejected = validate_market_candles(invalid, "5m", start + timedelta(minutes=5))
    assert accepted == []
    assert any("invalid high" in reason for reason in rejected)


def _fake_info() -> SimpleNamespace:
    return SimpleNamespace(
        start_time=datetime(2026, 1, 1, tzinfo=UTC),
        workflow_id="wf-1",
        run_id="run-1",
    )


def _activity_name(activity: object) -> str:
    return str(getattr(activity, "__name__", activity))


def _activity_values(args: tuple, kwargs: dict) -> object:
    values = kwargs.get("args")
    if values is not None:
        return values
    return args[0] if args and isinstance(args[0], list) else args


def test_workflow_sequential_results_and_completed_status(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(workflow_module.workflow, "info", _fake_info)
    calls: list[tuple[str, Any]] = []

    async def execute_activity(activity, *args, **kwargs):
        name = _activity_name(activity)
        calls.append((name, _activity_values(args, kwargs)))
        if name == "create_cycle":
            return {"cycle_id": "cycle-1"}
        if name == "fetch_market_data":
            return {"data_ready": True, "candles_ref": "ref"}
        if name == "analyze_market":
            return {"data_ready": True, "analysis": {}, "candles_ref": "ref"}
        if name == "decide_trade":
            return {
                "decision": "NOT_QUALIFIED",
                "decision_id": f"decision-{calls[-1][0]}",
                "signal_id": "signal-1",
            }
        if name == "finalize_trade_decisions":
            return {"decisions": [], "buy_count": 0, "no_trade_count": 0}
        if name == "update_cycle_status":
            return {"status": "COMPLETED"}
        return {}

    monkeypatch.setattr(workflow_module.workflow, "execute_activity", execute_activity)
    results = asyncio.run(TradingWorkflow().run(TradingWorkflowInput(user_id="user-1")))
    statuses = [value for name, value in calls if name == "update_cycle_status"]
    assert [result.symbol for result in results] == list(workflow_module.SYMBOLS)
    assert len(workflow_module.SYMBOLS) == 9
    assert statuses[-1][1] == "COMPLETED"


def test_workflow_stop_skips_remaining_pairs(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(workflow_module.workflow, "info", _fake_info)
    instance = TradingWorkflow()
    statuses: list[str] = []

    async def execute_activity(activity, *args, **kwargs):
        name = _activity_name(activity)
        if name == "create_cycle":
            return {"cycle_id": "cycle-1"}
        if name == "analyze_market":
            return {"data_ready": True, "analysis": {}, "candles_ref": "ref"}
        if name == "decide_trade":
            return {"decision": "NOT_QUALIFIED", "decision_id": "decision-1"}
        if name == "finalize_trade_decisions":
            return {"decisions": [], "buy_count": 0, "no_trade_count": 0}
        if name == "fetch_market_data":
            return {"data_ready": True, "candles_ref": "ref"}
        if name == "record_pair_result":
            values = _activity_values(args, kwargs)
            if values[1] == workflow_module.SYMBOLS[0]:
                instance.request_stop()
        if name == "update_cycle_status":
            values = _activity_values(args, kwargs)
            statuses.append(str(values[1]))
        return {}

    monkeypatch.setattr(workflow_module.workflow, "execute_activity", execute_activity)
    results = asyncio.run(instance.run(TradingWorkflowInput(user_id="user-1")))
    assert statuses == ["CANCELLED"]
    assert len(results) == 9
    assert [result.status for result in results[1:]] == ["SKIPPED"] * 8


def test_cycle_detail_includes_pair_results(monkeypatch: pytest.MonkeyPatch) -> None:
    from fastapi.testclient import TestClient

    from app.core.security import get_current_user
    from app.features.automation.services import AutomationService
    from app.main import app
    from app.shared.database.session import get_db

    cycle = SimpleNamespace(
        id="cycle-1",
        cycle_number=1,
        cycle_status="COMPLETED",
        scheduled_at=datetime(2026, 1, 1, tzinfo=UTC),
        started_at=None,
        completed_at=None,
        error_details=None,
    )
    pair = SimpleNamespace(
        symbol="BTCUSDT",
        pair_status="EXECUTED",
        decision="BUY",
        signal_id="signal-1",
        execution_result={"binance_order_id": "42"},
        error_details=None,
    )
    monkeypatch.setattr(AutomationService, "get_cycle", lambda self, user, cycle_id: cycle)
    monkeypatch.setattr(AutomationService, "list_pair_results", lambda self, cycle_id: [pair])
    client = TestClient(app)
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(
        user_id="user-1", role="TRADER"
    )
    app.dependency_overrides[get_db] = lambda: MagicMock()
    try:
        response = client.get("/api/v2/automation/cycles/cycle-1")
        assert response.status_code == 200
        assert response.json()["data"]["pair_results"][0]["symbol"] == "BTCUSDT"
    finally:
        app.dependency_overrides.clear()


def _market_candle(
    symbol: str, timeframe: str, index: int, minutes: int, price: float
) -> MarketCandle:
    start = datetime(2026, 1, 1, tzinfo=UTC) + timedelta(minutes=index * minutes)
    return MarketCandle(
        symbol=symbol,
        timeframe=timeframe,
        open_time=start,
        close_time=start + timedelta(minutes=minutes),
        open=price - 1,
        high=price + 1,
        low=price - 2,
        close=price,
        volume=10,
        provider="coinmarketcap",
        provider_market_id=symbol.removesuffix("USDT"),
        retrieved_at=start,
    )


def test_sync_pair_marks_fresh_candles_ready(monkeypatch: pytest.MonkeyPatch) -> None:
    settings = Settings(
        market_data_timeframes="5m",
        market_data_lookback=2,
        market_data_symbol_map="BTCUSDT:BTC",
        market_data_api_requests_per_minute=6000,
    )
    reference = datetime(2026, 1, 1, 0, 10, tzinfo=UTC)
    candles = [
        _market_candle("BTCUSDT", "5m", 0, 5, 100),
        _market_candle("BTCUSDT", "5m", 1, 5, 101),
    ]

    class Provider:
        name = "coinmarketcap"

        def fetch_ohlcv(self, symbol: str, timeframe: str, count: int) -> list[MarketCandle]:
            assert (symbol, timeframe, count) == ("BTCUSDT", "5m", 2)
            return candles

    monkeypatch.setattr(
        market_data_service.repositories,
        "get_pair",
        lambda db, symbol: SimpleNamespace(trading_status="ACTIVE"),
    )
    monkeypatch.setattr(
        market_data_service.repositories, "save_status", lambda *args, **kwargs: None
    )
    monkeypatch.setattr(
        market_data_service.repositories, "get_latest_open_time", lambda *args: None
    )
    monkeypatch.setattr(
        market_data_service.repositories, "upsert_candles", lambda db, rows: (len(rows), 0, [])
    )
    monkeypatch.setattr(
        market_data_service.repositories,
        "get_candles",
        lambda db, symbol, timeframe, limit: candles,
    )
    result = market_data_service.sync_pair(
        MagicMock(), "BTCUSDT", settings, provider=Provider(), now=reference
    )
    assert result.data_ready is True
    assert result.timeframes["5m"]["status"] == "READY"


def test_sync_pair_provider_failure_is_not_a_trade_decision(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    settings = Settings(
        market_data_timeframes="5m",
        market_data_symbol_map="BTCUSDT:BTC",
        market_data_api_requests_per_minute=6000,
        market_data_retry_max_attempts=1,
    )
    statuses: list[tuple[str, str]] = []

    class Provider:
        name = "coinmarketcap"

        def fetch_ohlcv(self, symbol: str, timeframe: str, count: int) -> list[MarketCandle]:
            raise MarketDataProviderError("provider unavailable")

    monkeypatch.setattr(
        market_data_service.repositories,
        "get_pair",
        lambda db, symbol: SimpleNamespace(trading_status="ACTIVE"),
    )
    monkeypatch.setattr(
        market_data_service.repositories,
        "save_status",
        lambda db, symbol, timeframe, status, *args, **kwargs: statuses.append(
            (timeframe, status)
        ),
    )
    monkeypatch.setattr(
        market_data_service.repositories, "get_latest_open_time", lambda *args: None
    )
    result = market_data_service.sync_pair(
        MagicMock(), "BTCUSDT", settings, provider=Provider()
    )
    assert result.data_ready is False
    assert statuses[-1] == ("5m", "UNAVAILABLE")


def test_workflow_data_failure_is_failed_not_no_trade(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(workflow_module.workflow, "info", _fake_info)
    calls: list[str] = []

    async def execute_activity(activity, *args, **kwargs):
        name = _activity_name(activity)
        calls.append(name)
        if name == "create_cycle":
            return {"cycle_id": "cycle-1"}
        if name == "fetch_market_data":
            return {"data_ready": False, "error": "Market data is incomplete."}
        if name == "finalize_trade_decisions":
            return {"decisions": [], "buy_count": 0, "no_trade_count": 0}
        return {}

    monkeypatch.setattr(workflow_module.workflow, "execute_activity", execute_activity)
    results = asyncio.run(TradingWorkflow().run(TradingWorkflowInput(user_id="user-1")))
    assert results[0].status == "FAILED"
    assert "decide_trade" not in calls
    assert "finalize_trade_decisions" not in calls


def test_analyze_snapshot_produces_structured_analysis() -> None:
    timeframes = {"5m": 5, "15m": 15, "1h": 60, "4h": 240}
    candles = {
        timeframe: [
            _market_candle("BTCUSDT", timeframe, index, minutes, 100 + index)
            for index in range(30)
        ]
        for timeframe, minutes in timeframes.items()
    }
    snapshot = {
        "symbol": "BTCUSDT",
        "data_ready": True,
        "data_status": {timeframe: "READY" for timeframe in timeframes},
        "candle_details": {timeframe: {} for timeframe in timeframes},
        "candles": candles,
    }
    result = analyze_snapshot(snapshot, Settings())
    summary = result["analysis"]["5m"]
    assert result["data_ready"] is True
    assert result["analysis_version"] == "market-analysis-v1"
    assert summary["ema_9"] is not None
    assert summary["rsi_14"] is not None
    assert summary["market_structure"]["classification"] in {"BULLISH", "BEARISH", "UNDEFINED"}
    assert summary["analysis_score"]["score"] >= 0


def test_admin_monitoring_requires_admin_role() -> None:
    from fastapi.testclient import TestClient

    from app.core.security import get_current_user
    from app.main import app
    from app.shared.database.session import get_db

    client = TestClient(app)
    app.dependency_overrides[get_current_user] = lambda: SimpleNamespace(
        user_id="admin", role="TRADER"
    )
    app.dependency_overrides[get_db] = lambda: MagicMock()
    try:
        response = client.get("/api/v2/admin/monitoring")
        assert response.status_code == 403
    finally:
        app.dependency_overrides.clear()
