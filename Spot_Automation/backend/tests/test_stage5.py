import asyncio
from dataclasses import replace
from decimal import Decimal
from types import SimpleNamespace
from typing import Any

import pytest
from temporalio import activity

from app.core.config import Settings
from app.features.trading.activities import trade_execution as execution
from app.features.trading.strategy.types import SymbolFilters
from app.infrastructure.binance.client import BinanceClient
from app.infrastructure.binance.errors import ExchangeError

SYMBOL = "BTCUSDT"
USER_ID = "user-1"
DECISION_ID = "decision-1"
SIGNAL_ID = "signal-1"
FILTERS = SymbolFilters(0.01, 0.001, 0.01, 10)
CONTRACT_KEYS = {
    "status",
    "symbol",
    "decision_id",
    "signal_id",
    "user_id",
    "order_id",
    "client_order_id",
    "requested_quantity",
    "filled_quantity",
    "remaining_quantity",
    "average_price",
    "fee",
    "stop_loss",
    "take_profit",
    "position_id",
    "strategy_reference",
    "protection_status",
    "execution_rule_version",
    "workflow_status",
}


def decision(**overrides: Any) -> dict[str, Any]:
    values: dict[str, Any] = {
        "decision_stage": "FINAL",
        "decision": "BUY",
        "symbol": SYMBOL,
        "rank": 1,
        "decision_id": DECISION_ID,
        "signal_id": SIGNAL_ID,
        "strategy_signal_id": "strategy-signal-1",
        "strategy_decision_id": "strategy-decision-1",
        "entry_price": 100.0,
        "planned_entry_price": 99.5,
        "stop_loss": 95.0,
        "take_profit": 130.0,
        "net_risk_reward": 6.0,
        "approved_quantity": 10.0,
        "allocated_capital": 1000.0,
        "risk_amount": 50.0,
        "estimated_fees": 0.2,
        "decision_rule_version": "decision-v2",
        "decision_timestamp": "2026-01-01T00:00:00Z",
        "failed_conditions": [],
        "rejection_reason": None,
    }
    values.update(overrides)
    return values


def payload(**overrides: Any) -> dict[str, Any]:
    values: dict[str, Any] = {
        "user_id": USER_ID,
        "symbol": SYMBOL,
        "decision": decision(),
        "decision_id": DECISION_ID,
    }
    values.update(overrides)
    return values


class FakeSession:
    def __init__(self) -> None:
        self.closed = False

    def close(self) -> None:
        self.closed = True


class FakeExchange:
    def __init__(
        self,
        *,
        filters: SymbolFilters = FILTERS,
        ask: float = 100.0,
        free: float = 1000.0,
        locked: float = 0.0,
        equity: float = 10000.0,
        statuses: list[Any] | None = None,
        placed: dict[str, Any] | None = None,
        place_error: Exception | None = None,
        fee: float = 0.0,
    ) -> None:
        self.filters = filters
        self.ask = ask
        self.free = free
        self.locked = locked
        self.equity = equity
        self.statuses = list(statuses or [])
        self.placed = placed or {
            "orderId": 77,
            "status": "NEW",
            "executedQty": "0",
            "cummulativeQuoteQty": "0",
        }
        self.place_error = place_error
        self.fee = fee
        self.calls: list[tuple[Any, ...]] = []

    def exchange_info(self, symbol: str) -> SymbolFilters:
        self.calls.append(("filters", symbol))
        return self.filters

    def ask_price(self, symbol: str) -> float:
        self.calls.append(("ask", symbol))
        return self.ask

    def asset_balance(self, asset: str = "USDT") -> tuple[float, float]:
        self.calls.append(("balance", asset))
        return self.free, self.locked

    def account_equity_usdt(self) -> float:
        self.calls.append(("equity",))
        return self.equity

    def order_status(self, symbol: str, client_order_id: str) -> dict[str, Any]:
        self.calls.append(("status", client_order_id))
        if self.statuses:
            value = self.statuses.pop(0)
            if isinstance(value, Exception):
                raise value
            return value
        return {"orderId": 77, "status": "NEW", "executedQty": "0", "cummulativeQuoteQty": "0"}

    def market_buy(self, symbol: str, quantity: float, client_order_id: str) -> dict[str, Any]:
        self.calls.append(("buy", client_order_id, quantity))
        if self.place_error:
            raise self.place_error
        return self.placed

    def order_fees(self, symbol: str, order_id: str | int) -> float:
        self.calls.append(("fees", order_id))
        return self.fee


class Harness:
    def __init__(self) -> None:
        self.settings = Settings(live_trading_enabled=True, live_trading_verified=True)
        self.state: dict[str, list[Any]] = {
            "executions": [],
            "orders": [],
            "positions": [],
            "sessions": [],
        }

    def attach(self, monkeypatch: pytest.MonkeyPatch, exchange: FakeExchange) -> None:
        monkeypatch.setattr(
            execution, "get_user_binance_client", lambda session, user_id: exchange
        )


@pytest.fixture
def harness(monkeypatch: pytest.MonkeyPatch) -> Harness:
    result = Harness()

    def session_factory() -> FakeSession:
        session = FakeSession()
        result.state["sessions"].append(session)
        return session

    def save_execution(session: Any, values: dict[str, Any]) -> Any:
        result.state["executions"].append(values)
        return SimpleNamespace(id=f"execution-{len(result.state['executions'])}")

    def save_order(session: Any, values: dict[str, Any]) -> Any:
        result.state["orders"].append(values)
        return SimpleNamespace(id=f"order-{len(result.state['orders'])}")

    def save_position(session: Any, values: dict[str, Any]) -> Any:
        result.state["positions"].append(values)
        return SimpleNamespace(id=f"position-{len(result.state['positions'])}")

    monkeypatch.setattr(execution, "get_settings", lambda: result.settings)
    monkeypatch.setattr(execution, "SessionLocal", session_factory)
    monkeypatch.setattr(
        execution,
        "SubscriptionRepository",
        lambda session: SimpleNamespace(get_active_subscription=lambda user_id: object()),
    )
    monkeypatch.setattr(execution, "save_execution", save_execution)
    monkeypatch.setattr(execution, "save_order", save_order)
    monkeypatch.setattr(execution, "save_position", save_position)
    return result


def buys(exchange: FakeExchange) -> list[tuple[Any, ...]]:
    return [call for call in exchange.calls if call[0] == "buy"]


def test_non_final_decision_is_skipped_without_exchange_or_session(
    harness: Harness, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(
        execution,
        "get_user_binance_client",
        lambda *args, **kwargs: pytest.fail("exchange must not be touched"),
    )
    for override in ({"decision": "NO_TRADE"}, {"decision_stage": "STRATEGY"}):
        update = payload()
        update["decision"] = decision(**override)
        result = asyncio.run(execution.execute_trade(update))
        assert result == {"status": "SKIPPED", "symbol": SYMBOL}
    assert harness.state["sessions"] == []


def test_live_disabled_hard_gate_records_rejection_without_credentials(
    harness: Harness, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(execution, "get_settings", Settings)
    monkeypatch.setattr(
        execution,
        "get_user_binance_client",
        lambda *args, **kwargs: pytest.fail("exchange must not be touched"),
    )
    result = asyncio.run(execution.execute_trade(payload()))
    assert result == {
        "status": "SKIPPED_LIVE_DISABLED",
        "symbol": SYMBOL,
        "reason": "Live trading is disabled until verification.",
        "decision_id": DECISION_ID,
    }
    assert len(harness.state["executions"]) == 1
    saved = harness.state["executions"][0]
    assert saved["execution_status"] == "REJECTED"
    assert saved["decision_id"] == DECISION_ID
    assert saved["client_order_id"] is None
    assert "api_key" not in saved and "api_secret" not in saved
    assert harness.state["orders"] == [] and harness.state["positions"] == []
    assert all(session.closed for session in harness.state["sessions"])


def test_no_decision_id_skips_live_disabled_persistence(
    harness: Harness, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(execution, "get_settings", Settings)
    values = payload(decision=decision(decision_id=None))
    values.pop("decision_id")
    result = asyncio.run(execution.execute_trade(values))
    assert result["status"] == "SKIPPED_LIVE_DISABLED"
    assert harness.state["executions"] == []


def test_price_deviation_is_rejected_before_placement(
    harness: Harness, monkeypatch: pytest.MonkeyPatch
) -> None:
    exchange = FakeExchange(ask=100.6)
    harness.attach(monkeypatch, exchange)
    result = asyncio.run(execution.execute_trade(payload()))
    assert result["status"] == "REJECTED"
    assert "deviation" in result["reason"].lower()
    assert buys(exchange) == []
    assert harness.state["positions"] == []
    assert harness.state["executions"][0]["execution_status"] == "REJECTED"


def test_partial_fill_creates_position_with_actual_price_and_fee(
    harness: Harness, monkeypatch: pytest.MonkeyPatch
) -> None:
    partial = {
        "orderId": 77,
        "status": "PARTIALLY_FILLED",
        "executedQty": "0.4",
        "cummulativeQuoteQty": "40",
    }
    exchange = FakeExchange(
        statuses=[ExchangeError("Order does not exist.", -2013), partial], fee=0.04
    )
    harness.attach(monkeypatch, exchange)
    heartbeats: list[dict[str, Any]] = []
    monkeypatch.setattr(activity, "heartbeat", lambda details: heartbeats.append(details))
    result = asyncio.run(execution.execute_trade(payload()))

    assert set(result) >= CONTRACT_KEYS
    assert result["status"] == "PARTIALLY_FILLED"
    assert result["workflow_status"] == "PARTIAL"
    assert result["order_id"] == "77"
    assert result["client_order_id"] == f"v2-{DECISION_ID}"[:36]
    assert result["filled_quantity"] == 0.4
    assert result["requested_quantity"] > 0.4
    assert result["remaining_quantity"] == pytest.approx(
        result["requested_quantity"] - 0.4
    )
    assert result["average_price"] == 100.0
    assert result["fee"] == 0.04
    assert result["stop_loss"] == 95.0 and result["take_profit"] == 130.0
    assert result["position_id"] == "position-1"
    assert result["protection_status"] == "PENDING"
    assert result["execution_rule_version"] == harness.settings.execution_rule_version
    assert result["strategy_reference"]["strategy_signal_id"] == "strategy-signal-1"
    assert len(buys(exchange)) == 1
    assert heartbeats and heartbeats[0]["attempt"] == 1

    saved = harness.state["executions"][0]
    assert saved["client_order_id"] == result["client_order_id"]
    assert saved["reconciliation_status"] == "NONE"
    assert saved["completed_at"] is not None
    assert saved["entry_fee"] == Decimal("0.04")
    assert saved["remaining_quantity"] == Decimal(str(result["remaining_quantity"]))
    assert harness.state["orders"][0]["client_order_id"] == result["client_order_id"]
    position = harness.state["positions"][0]
    assert position["entry_price"] == Decimal("100")
    assert position["current_quantity"] == Decimal("0.4")
    assert position["strategy_reference"] == "strategy-decision-1"


def test_failed_verification_does_not_resubmit_and_requires_reconciliation(
    harness: Harness, monkeypatch: pytest.MonkeyPatch
) -> None:
    exchange = FakeExchange(
        statuses=[ExchangeError("missing", -2013), ExchangeError("timeout")],
        place_error=ExchangeError("timeout"),
    )
    harness.attach(monkeypatch, exchange)
    result = asyncio.run(execution.execute_trade(payload()))
    assert result["status"] == "RECONCILIATION_REQUIRED"
    assert result["workflow_status"] == "RECONCILIATION_REQUIRED"
    assert result["client_order_id"] == f"v2-{DECISION_ID}"[:36]
    assert len(buys(exchange)) == 1
    assert harness.state["executions"][0]["reconciliation_status"] == "RECONCILIATION_REQUIRED"
    assert harness.state["positions"] == []


def test_unknown_order_status_never_resubmits(
    harness: Harness, monkeypatch: pytest.MonkeyPatch
) -> None:
    exchange = FakeExchange(
        statuses=[
            ExchangeError("missing", -2013),
            {"orderId": 77, "status": "UNKNOWN"},
        ],
        place_error=ExchangeError("ambiguous response"),
    )
    harness.attach(monkeypatch, exchange)
    result = asyncio.run(execution.execute_trade(payload()))
    assert result["status"] == "RECONCILIATION_REQUIRED"
    assert result["workflow_status"] == "RECONCILIATION_REQUIRED"
    assert "UNKNOWN" in result["reason"]
    assert len(buys(exchange)) == 1
    assert harness.state["positions"] == []


def test_existing_order_is_reused_idempotently(
    harness: Harness, monkeypatch: pytest.MonkeyPatch
) -> None:
    filled = {
        "orderId": 88,
        "status": "FILLED",
        "executedQty": "2",
        "cummulativeQuoteQty": "202",
    }
    exchange = FakeExchange(statuses=[filled], fee=0.2)
    harness.attach(monkeypatch, exchange)
    result = asyncio.run(execution.execute_trade(payload()))
    assert result["status"] == "FILLED"
    assert result["workflow_status"] == "FILLED"
    assert result["order_id"] == "88"
    assert result["filled_quantity"] == 2
    assert result["average_price"] == 101.0
    assert result["remaining_quantity"] == pytest.approx(result["requested_quantity"] - 2)
    assert result["position_id"] == "position-1"
    assert buys(exchange) == []


def test_zero_fill_never_creates_a_position(
    harness: Harness, monkeypatch: pytest.MonkeyPatch
) -> None:
    canceled = {
        "orderId": 99,
        "status": "CANCELED",
        "executedQty": "0",
        "cummulativeQuoteQty": "0",
    }
    exchange = FakeExchange(statuses=[canceled])
    harness.attach(monkeypatch, exchange)
    result = asyncio.run(execution.execute_trade(payload()))
    assert result["status"] == "CANCELED"
    assert result["workflow_status"] == "REJECTED"
    assert result["position_id"] is None
    assert result["filled_quantity"] == 0
    assert harness.state["positions"] == []


def test_quantity_never_increases_risk_to_reach_exchange_minimum(
    harness: Harness, monkeypatch: pytest.MonkeyPatch
) -> None:
    exchange = FakeExchange(free=20.0, equity=10000.0)
    harness.attach(monkeypatch, exchange)
    result = asyncio.run(
        execution.execute_trade(payload(decision=decision(allocated_capital=5.0)))
    )
    assert result["status"] == "REJECTED"
    assert "quantity is invalid" in result["reason"].lower()
    assert buys(exchange) == []
    assert harness.state["positions"] == []


def test_symbol_filters_keep_four_positional_fields_and_parse_limits(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    legacy = SymbolFilters(0.01, 0.001, 0.01, 10)
    assert (legacy.status, legacy.is_spot_trading, legacy.max_qty, legacy.max_notional) == (
        "TRADING",
        True,
        float("inf"),
        float("inf"),
    )
    client = BinanceClient(Settings(binance_api_key="key", binance_api_secret="secret"))
    payload_info = {
        "symbols": [
            {
                "status": "BREAK",
                "isSpotTradingAllowed": False,
                "filters": [
                    {
                        "filterType": "PRICE_FILTER",
                        "tickSize": "0.01",
                        "minPrice": "0.01",
                        "maxPrice": "1000",
                    },
                    {
                        "filterType": "LOT_SIZE",
                        "stepSize": "0.001",
                        "minQty": "0.001",
                        "maxQty": "500",
                    },
                    {
                        "filterType": "NOTIONAL",
                        "minNotional": "10",
                        "maxNotional": "9000",
                    },
                ],
            }
        ]
    }
    monkeypatch.setattr(client, "_request", lambda *args, **kwargs: payload_info)
    assert client.exchange_info("BTCUSDT") == SymbolFilters(
        0.01, 0.001, 0.01, 10, "BREAK", False, 500, 9000
    )
    assert replace(legacy, status="HALT").status == "HALT"


def test_binance_client_helpers_use_signed_spot_endpoints(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    client = BinanceClient(Settings(binance_api_key="key", binance_api_secret="secret"))
    calls: list[tuple[str, str, dict[str, Any], bool]] = []

    def fake_request(
        method: str, path: str, params: dict[str, Any] | None = None, signed: bool = False
    ) -> Any:
        calls.append((method, path, dict(params or {}), signed))
        if path == "/api/v3/account":
            return {
                "balances": [
                    {"asset": "USDT", "free": "100", "locked": "2"},
                    {"asset": "BTC", "free": "1", "locked": "0.5"},
                ]
            }
        if path == "/api/v3/openOrders":
            return [{"orderId": 42}]
        return {"orderId": 42, "orderListId": 7}

    monkeypatch.setattr(client, "_request", fake_request)
    assert client.open_orders("BTCUSDT") == [{"orderId": 42}]
    assert client.open_orders() == [{"orderId": 42}]
    assert client.asset_balance("BTC") == (1.0, 0.5)
    assert client.asset_balance() == (100.0, 2.0)
    assert client.available_usdt() == 100.0
    assert client.cancel_order("BTCUSDT", client_order_id="cid")["orderId"] == 42
    assert client.cancel_order("BTCUSDT", order_id=9)["orderId"] == 42
    assert client.market_sell("BTCUSDT", 1.0, "sell-1")["orderId"] == 42
    oco = client.place_oco_order("BTCUSDT", 1.0, 90.0, 89.9, 130.0, "protect-1")
    assert oco["orderListId"] == 7

    assert [call[0] for call in calls] == [
        "GET",
        "GET",
        "GET",
        "GET",
        "GET",
        "DELETE",
        "DELETE",
        "POST",
        "POST",
    ]
    assert all(call[3] for call in calls)
    assert calls[0][1:3] == ("/api/v3/openOrders", {"symbol": "BTCUSDT"})
    assert calls[1][2] == {}
    assert calls[5][2] == {"symbol": "BTCUSDT", "origClientOrderId": "cid"}
    assert calls[6][2] == {"symbol": "BTCUSDT", "orderId": 9}
    market = calls[7]
    assert market[1] == "/api/v3/order"
    assert market[2] == {
        "symbol": "BTCUSDT",
        "side": "SELL",
        "type": "MARKET",
        "quantity": 1.0,
        "newClientOrderId": "sell-1",
    }
    protection = calls[8]
    assert protection[1] == "/api/v3/order/oco"
    assert protection[2] == {
        "symbol": "BTCUSDT",
        "side": "SELL",
        "quantity": 1.0,
        "price": 130.0,
        "stopPrice": 90.0,
        "stopLimitPrice": 89.9,
        "stopLimitTimeInForce": "GTC",
        "timeInForce": "GTC",
        "listClientOrderId": "protect-1",
    }
    assert not any("margin" in call[1] or "futures" in call[1] for call in calls)
