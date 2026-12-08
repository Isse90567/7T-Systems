import asyncio
from datetime import UTC, datetime
from decimal import Decimal
from types import SimpleNamespace
from typing import Any

import pytest

from app.core.config import Settings
from app.features.trading import repositories as repo
from app.features.trading.activities import position_lifecycle as lifecycle
from app.features.trading.models import (
    OpenPosition,
    PositionExit,
    TradeExecution,
    TradeOrder,
    TradingDecisionModel,
)
from app.features.trading.schemas import (
    DecisionOut,
    ExecutionOut,
    OrderOut,
    PositionExitOut,
    PositionOut,
)
from app.features.trading.workflows import position_workflow
from app.infrastructure.binance.errors import ExchangeError

NOW = datetime.now(UTC)


class FakeDB:
    def __init__(
        self,
        scalar: Any = None,
        rows: list[Any] | None = None,
        entities: dict[str, Any] | None = None,
        count: int = 0,
    ) -> None:
        self._scalar = scalar
        self._rows = rows or []
        self._entities = entities or {}
        self._count = count
        self.added: list[Any] = []
        self.refreshed: list[Any] = []
        self.statements: list[Any] = []
        self.commits = 0

    def scalar(self, statement: Any) -> Any:
        self.statements.append(statement)
        return self._scalar

    def scalars(self, statement: Any) -> Any:
        self.statements.append(statement)
        return SimpleNamespace(all=lambda: self._rows)

    def get(self, model: Any, key: str) -> Any:
        return self._entities.get(key)

    def execute(self, statement: Any) -> Any:
        self.statements.append(statement)
        return SimpleNamespace(scalar_one=lambda: self._count)

    def add(self, entity: Any) -> None:
        self.added.append(entity)

    def commit(self) -> None:
        self.commits += 1

    def refresh(self, entity: Any) -> None:
        self.refreshed.append(entity)

    def close(self) -> None:
        return None


class Recorder:
    def __init__(self) -> None:
        self.calls: list[tuple[str, tuple[Any, ...], dict[str, Any]]] = []
        self.updates: list[tuple[Any, str, dict[str, Any]]] = []
        self.notifications: list[dict[str, Any]] = []
        self.exits: list[dict[str, Any]] = []

    def call(self, name: str, *args: Any, **kwargs: Any) -> None:
        self.calls.append((name, args, kwargs))

    def update(self, session: Any, position_id: str, values: dict[str, Any]) -> None:
        self.updates.append((session, position_id, values))

    async def notify(self, payload: dict[str, Any]) -> dict[str, Any]:
        self.notifications.append(payload)
        return {"created": True, "notification_id": f"n{len(self.notifications)}"}

    def save_exit(self, session: Any, payload: dict[str, Any]) -> Any:
        self.exits.append(payload)
        return SimpleNamespace(id=f"x{len(self.exits)}", **payload)


def patch_activity(
    monkeypatch: pytest.MonkeyPatch,
    recorder: Recorder,
    *,
    settings: Settings | None = None,
) -> None:
    monkeypatch.setattr(lifecycle, "get_settings", lambda: settings or Settings())
    monkeypatch.setattr(lifecycle, "SessionLocal", lambda: FakeDB())
    monkeypatch.setattr(lifecycle, "update_position", recorder.update)
    monkeypatch.setattr(lifecycle, "create_notification", recorder.notify)


def live_settings() -> Settings:
    return Settings(live_trading_enabled=True, live_trading_verified=True)


def decision_payload(**overrides: Any) -> dict[str, Any]:
    payload: dict[str, Any] = {
        "symbol": "BTCUSDT",
        "decision": "BUY",
        "signal_id": "signal-1",
        "entry_price": 100.5,
        "stop_loss": 94,
        "take_profit": 120,
        "risk_reward": 2.5,
        "rank": 2,
        "strategy_signal_id": "strategy-signal-1",
        "strategy_decision_id": "strategy-decision-1",
        "approved_quantity": "0.25",
        "allocated_capital": 25.125,
        "risk_amount": 1.625,
        "estimated_fees": 0.05,
        "failed_conditions": ["one"],
        "validation_results": {"risk": True},
        "decision_inputs": {"ask": 100.5},
        "rule_version": "decision-v3",
    }
    payload.update(overrides)
    return payload


def position_row(**overrides: Any) -> SimpleNamespace:
    values: dict[str, Any] = {
        "id": "position-1",
        "user_id": "user-1",
        "symbol": "BTCUSDT",
        "entry_price": Decimal("100"),
        "current_quantity": Decimal("1"),
        "remaining_quantity": Decimal("1"),
        "stop_loss": Decimal("94"),
        "take_profit": Decimal("120"),
        "unrealized_pnl": Decimal("0"),
        "realized_pnl": Decimal("0"),
        "entry_fee": Decimal("0.1"),
        "exit_fee": Decimal("0"),
        "position_status": "OPEN",
        "protection_status": "PENDING",
        "protective_orders": None,
        "reconciliation_status": "NONE",
    }
    values.update(overrides)
    return SimpleNamespace(**values)


def test_stage6_models_and_schemas_serialize_existing_rows_with_defaults() -> None:
    assert {
        "decision_stage",
        "rank",
        "strategy_signal_id",
        "strategy_decision_id",
        "approved_quantity",
        "allocated_capital",
        "risk_amount",
        "estimated_fees",
        "failed_conditions",
        "validation_results",
        "decision_inputs",
        "rule_version",
    } <= set(TradingDecisionModel.__table__.columns.keys())
    assert {
        "client_order_id",
        "remaining_quantity",
        "completed_at",
        "reconciliation_status",
        "protection_status",
    } <= set(TradeExecution.__table__.columns.keys())
    assert "client_order_id" in TradeOrder.__table__.columns
    assert {
        "decision_id",
        "strategy_reference",
        "entry_fee",
        "exit_fee",
        "realized_pnl",
        "remaining_quantity",
        "protection_status",
        "protective_orders",
        "reconciliation_status",
        "last_monitored_at",
    } <= set(OpenPosition.__table__.columns.keys())
    assert {
        "position_id",
        "side",
        "quantity",
        "fee",
        "client_order_id",
        "realized_pnl",
        "exit_timestamp",
    } <= set(PositionExit.__table__.columns.keys())

    decision = TradingDecisionModel(
        id="d1",
        user_id="u1",
        workflow_run_id="r1",
        symbol="BTCUSDT",
        decision_type="BUY",
        signal_id="s1",
        decision_timestamp=NOW,
    )
    decision_out = DecisionOut.model_validate(decision).model_dump(mode="json")
    assert decision_out["decision_stage"] == "FINAL"
    assert decision_out["rank"] is None
    assert decision_out["failed_conditions"] is None

    execution = TradeExecution(
        id="e1",
        decision_id="d1",
        user_id="u1",
        symbol="BTCUSDT",
        execution_status="FILLED",
        requested_quantity=Decimal("1"),
        filled_quantity=Decimal("1"),
    )
    execution_out = ExecutionOut.model_validate(execution).model_dump(mode="json")
    assert execution_out["client_order_id"] is None
    assert execution_out["protection_status"] is None

    order = TradeOrder(
        id="o1",
        execution_id="e1",
        binance_order_id="1",
        order_type="MARKET",
        order_side="BUY",
        order_quantity=Decimal("1"),
        filled_quantity=Decimal("1"),
        order_status="FILLED",
    )
    assert OrderOut.model_validate(order).model_dump(mode="json")["client_order_id"] is None

    position = OpenPosition(
        id="p1",
        user_id="u1",
        execution_id="e1",
        symbol="BTCUSDT",
        entry_price=Decimal("100"),
        current_quantity=Decimal("1"),
        stop_loss=Decimal("94"),
        take_profit=Decimal("120"),
        unrealized_pnl=Decimal("0"),
        position_status="OPEN",
        opened_at=NOW,
    )
    position_out = PositionOut.model_validate(position).model_dump(mode="json")
    assert position_out["remaining_quantity"] is None
    assert position_out["protection_status"] is None

    exit_row = PositionExit(
        id="x1", position_id="p1", user_id="u1", symbol="BTCUSDT", quantity=Decimal("1")
    )
    exit_out = PositionExitOut.model_validate(exit_row).model_dump(mode="json")
    assert exit_out["side"] == "SELL"
    assert exit_out["status"] == "PENDING"
    assert exit_out["realized_pnl"] is None


def test_save_decision_persists_new_fields_and_keeps_signal_id_idempotency() -> None:
    db = FakeDB()
    saved = repo.save_decision(db, "run-1", "user-1", decision_payload())
    assert saved.decision_stage == "FINAL"
    assert saved.rank == 2
    assert saved.strategy_signal_id == "strategy-signal-1"
    assert saved.strategy_decision_id == "strategy-decision-1"
    assert saved.approved_quantity == Decimal("0.25")
    assert saved.allocated_capital == Decimal("25.125")
    assert saved.risk_amount == Decimal("1.625")
    assert saved.estimated_fees == Decimal("0.05")
    assert saved.failed_conditions == ["one"]
    assert saved.validation_results == {"risk": True}
    assert saved.decision_inputs == {"ask": 100.5}
    assert saved.rule_version == "decision-v3"
    assert len(db.added) == 1

    strategy_db = FakeDB()
    strategy = repo.save_decision(
        strategy_db, "run-2", "user-1", decision_payload(decision="NOT_QUALIFIED")
    )
    assert strategy.decision_stage == "STRATEGY"
    overridden = repo.save_decision(
        FakeDB(), "run-3", "user-1", decision_payload(decision="QUALIFIED", decision_stage="FINAL")
    )
    assert overridden.decision_stage == "FINAL"

    db._scalar = saved
    repeated = repo.save_decision(db, "other-run", "user-2", decision_payload(rank=9))
    assert repeated is saved
    assert repeated.rank == 2
    assert len(db.added) == 1


def test_save_decision_converts_invalid_decimals_to_none() -> None:
    db = FakeDB()
    saved = repo.save_decision(
        db,
        "run-1",
        "user-1",
        decision_payload(entry_price="not-a-number", risk_amount=float("nan")),
    )
    assert saved.entry_price is None
    assert saved.risk_amount is None


def test_repository_position_queries_updates_and_exits() -> None:
    rows = [position_row(), position_row(id="position-2", position_status="CLOSING")]
    db = FakeDB(rows=rows)
    listed = repo.list_open_positions(db, "user-1")
    assert listed == rows
    sql = str(db.statements[-1].compile(compile_kwargs={"literal_binds": True}))
    assert all(status in sql for status in repo.EXPOSED_POSITION_STATUSES)
    assert "'user-1'" in sql

    target = position_row()
    updates = FakeDB(entities={target.id: target})
    changed = repo.update_position(
        updates,
        target.id,
        {
            "position_status": "PARTIALLY_CLOSED",
            "remaining_quantity": Decimal("0.5"),
            "protection_status": "ACTIVE",
            "unknown_field": "ignored",
        },
    )
    assert changed is target
    assert target.position_status == "PARTIALLY_CLOSED"
    assert target.remaining_quantity == Decimal("0.5")
    assert target.protection_status == "ACTIVE"
    assert not hasattr(target, "unknown_field")
    assert updates.commits == 1

    exit_db = FakeDB()
    exit_payload = {
        "position_id": "position-1",
        "user_id": "user-1",
        "symbol": "BTCUSDT",
        "side": "SELL",
        "quantity": Decimal("1"),
        "client_order_id": "exit-position",
        "status": "FILLED",
    }
    created = repo.save_exit(exit_db, exit_payload)
    assert created.position_id == "position-1"
    assert len(exit_db.added) == 1

    exit_db._scalar = created
    exit_db._entities = {created.id: created}
    repeated = repo.save_exit(exit_db, {**exit_payload, "status": "RECONCILED"})
    assert repeated is created
    assert repeated.status == "RECONCILED"
    assert len(exit_db.added) == 1

    exits_db = FakeDB(rows=[created])
    assert repo.list_exits(exits_db, "user-1", "position-1") == [created]

    counts_db = FakeDB(count=4)
    assert repo.dashboard_counts(counts_db, "user-1")["open_positions"] == 4
    count_sql = str(counts_db.statements[-1].compile(compile_kwargs={"literal_binds": True}))
    assert all(status in count_sql for status in repo.EXPOSED_POSITION_STATUSES)


def test_place_protective_orders_live_disabled_makes_no_claim(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    recorder = Recorder()
    patch_activity(monkeypatch, recorder)

    def forbidden(*args: Any, **kwargs: Any) -> Any:
        raise AssertionError("no exchange calls when live trading is disabled")

    monkeypatch.setattr(lifecycle, "get_user_binance_client", forbidden)
    result = asyncio.run(
        lifecycle.place_protective_orders(
            {
                "position_id": "position-1",
                "user_id": "user-1",
                "symbol": "BTCUSDT",
                "filled_quantity": 1,
                "stop_loss": 94,
                "take_profit": 120,
            }
        )
    )
    assert result["protection_status"] == "DISABLED"
    assert result["protective_orders"] is None
    assert result["verification"]["verified"] is False
    assert recorder.updates[-1][2] == {"protection_status": "DISABLED"}
    assert not recorder.notifications


def test_place_protective_orders_requires_exchange_verification(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    recorder = Recorder()
    patch_activity(monkeypatch, recorder, settings=live_settings())
    client_id = lifecycle._oco_client_id("position-1")
    orders = [
        {
            "type": "STOP_LOSS_LIMIT",
            "origClientOrderId": client_id,
            "clientOrderId": client_id,
            "orderId": 11,
        },
        {
            "type": "TAKE_PROFIT_LIMIT",
            "origClientOrderId": client_id,
            "clientOrderId": client_id,
            "orderId": 12,
        },
    ]
    exchange = SimpleNamespace(
        place_oco_order=lambda *args: recorder.call("place_oco_order", *args),
        open_orders=lambda symbol: recorder.call("open_orders", symbol) or orders,
    )
    monkeypatch.setattr(lifecycle, "get_user_binance_client", lambda session, user: exchange)
    result = asyncio.run(
        lifecycle.place_protective_orders(
            {
                "position_id": "position-1",
                "user_id": "user-1",
                "symbol": "BTCUSDT",
                "filled_quantity": 2,
                "average_price": 100,
                "stop_loss": 94,
                "take_profit": 120,
            }
        )
    )
    assert result["protection_status"] == "ACTIVE"
    assert result["verification"]["verified"] is True
    assert result["client_order_id"] == client_id
    assert len(client_id) <= 36
    assert exchange_oco_call(recorder)[1:] == (2.0, 94.0, 94.0, 120.0, client_id)
    assert recorder.updates[-1][2]["protection_status"] == "ACTIVE"
    assert len(recorder.updates[-1][2]["protective_orders"]["orders"]) == 2
    assert not recorder.notifications


def exchange_oco_call(recorder: Recorder) -> tuple[Any, ...]:
    return next(args for name, args, _ in recorder.calls if name == "place_oco_order")


def test_place_protective_orders_failure_records_notification(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    recorder = Recorder()
    patch_activity(monkeypatch, recorder, settings=live_settings())

    def fail(*args: Any, **kwargs: Any) -> None:
        raise ExchangeError("OCO rejected")

    exchange = SimpleNamespace(place_oco_order=fail)
    monkeypatch.setattr(lifecycle, "get_user_binance_client", lambda session, user: exchange)
    result = asyncio.run(
        lifecycle.place_protective_orders(
            {
                "position_id": "position-1",
                "user_id": "user-1",
                "symbol": "BTCUSDT",
                "filled_quantity": 1,
                "stop_loss": 94,
                "take_profit": 120,
            }
        )
    )
    assert result["protection_status"] == "FAILED"
    assert result["protective_orders"] is None
    assert result["verification"]["verified"] is False
    assert recorder.updates[-1][2] == {"protection_status": "FAILED"}
    assert "OCO rejected" in recorder.notifications[0]["message"]


def test_reconcile_detects_quantity_discrepancy_and_missing_protection(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    recorder = Recorder()
    patch_activity(monkeypatch, recorder, settings=live_settings())
    monkeypatch.setattr(lifecycle, "get_position", lambda session, key: position_row())
    exchange = SimpleNamespace(
        asset_balance=lambda asset: recorder.call("asset_balance", asset) or (0.5, 0),
        open_orders=lambda symbol: [],
        ask_price=lambda symbol: 110.0,
    )
    monkeypatch.setattr(lifecycle, "get_user_binance_client", lambda session, user: exchange)
    result = asyncio.run(
        lifecycle.reconcile_position(
            {"position_id": "position-1", "user_id": "user-1", "symbol": "BTCUSDT"}
        )
    )
    assert result["status"] == "PARTIALLY_CLOSED"
    assert result["remaining_quantity"] == pytest.approx(0.5)
    assert result["binance_quantity"] == pytest.approx(0.5)
    assert result["unrealized_pnl"] == pytest.approx(4.945)
    assert result["reconciliation_status"] == "MISMATCH"
    assert result["protection_missing"] is True
    assert recorder.updates[-1][2]["remaining_quantity"] == pytest.approx(0.5)
    assert any(item["title"] == "Unprotected open position" for item in recorder.notifications)
    assert recorder.calls[0] == ("asset_balance", ("BTC",), {})


def test_reconcile_live_disabled_uses_database_only(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    recorder = Recorder()
    patch_activity(monkeypatch, recorder)
    monkeypatch.setattr(lifecycle, "get_position", lambda session, key: position_row())

    def forbidden(*args: Any, **kwargs: Any) -> Any:
        raise AssertionError("no exchange calls when live trading is disabled")

    monkeypatch.setattr(lifecycle, "get_user_binance_client", forbidden)
    result = asyncio.run(
        lifecycle.reconcile_position(
            {"position_id": "position-1", "user_id": "user-1", "symbol": "BTCUSDT"}
        )
    )
    assert result["status"] == "OPEN"
    assert result["reconciliation_status"] == "DISABLED"
    assert not recorder.notifications
    assert not recorder.calls


def test_close_position_live_gate_and_idempotent_exit(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    recorder = Recorder()
    patch_activity(monkeypatch, recorder)
    disabled = asyncio.run(
        lifecycle.close_position(
            {"position_id": "position-1", "user_id": "user-1", "symbol": "BTCUSDT"}
        )
    )
    assert disabled["status"] == "SKIPPED_LIVE_DISABLED"
    assert disabled["client_order_id"] == lifecycle._exit_client_id("position-1")

    recorder = Recorder()
    patch_activity(monkeypatch, recorder, settings=live_settings())
    monkeypatch.setattr(lifecycle, "get_position", lambda session, key: position_row())
    monkeypatch.setattr(lifecycle, "list_exits", lambda session, user, position_id: [])
    monkeypatch.setattr(lifecycle, "save_exit", recorder.save_exit)
    exchange = SimpleNamespace(
        order_status=lambda *args: {
            "orderId": 77,
            "status": "FILLED",
            "executedQty": 1,
            "cummulativeQuoteQty": 110,
        },
        order_fees=lambda symbol, order_id: 0.11,
        cancel_order=lambda *args, **kwargs: recorder.call("cancel_order", *args, **kwargs),
        asset_balance=lambda asset: (1, 0),
        market_sell=lambda *args: recorder.call("market_sell", *args),
    )
    monkeypatch.setattr(lifecycle, "get_user_binance_client", lambda session, user: exchange)
    result = asyncio.run(
        lifecycle.close_position(
            {"position_id": "position-1", "user_id": "user-1", "symbol": "BTCUSDT"}
        )
    )
    assert result["status"] == "CLOSED"
    assert result["realized_pnl"] == pytest.approx(9.79)
    assert result["exit_fee"] == pytest.approx(0.11)
    assert len(recorder.exits) == 1
    assert recorder.exits[0]["client_order_id"] == lifecycle._exit_client_id("position-1")
    assert recorder.updates[-1][2]["position_status"] == "CLOSED"
    assert not any(name == "market_sell" for name, _, _ in recorder.calls)

    existing_exit = SimpleNamespace(
        id="exit-1",
        client_order_id=lifecycle._exit_client_id("position-1"),
        quantity=Decimal("1"),
        status="FILLED",
    )
    monkeypatch.setattr(
        lifecycle, "list_exits", lambda session, user, position_id: [existing_exit]
    )
    repeated = asyncio.run(
        lifecycle.close_position(
            {"position_id": "position-1", "user_id": "user-1", "symbol": "BTCUSDT"}
        )
    )
    assert repeated["status"] == "CLOSED"
    assert len(recorder.exits) == 1
    assert not any(name == "market_sell" for name, _, _ in recorder.calls)


def test_close_position_unknown_status_never_resubmits(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    recorder = Recorder()
    patch_activity(monkeypatch, recorder, settings=live_settings())
    monkeypatch.setattr(lifecycle, "get_position", lambda session, key: position_row())
    monkeypatch.setattr(lifecycle, "list_exits", lambda session, user, position_id: [])

    def unknown(*args: Any, **kwargs: Any) -> None:
        raise ExchangeError("order does not exist", code=-2013)

    exchange = SimpleNamespace(
        order_status=unknown,
        market_sell=lambda *args: recorder.call("market_sell", *args),
    )
    monkeypatch.setattr(lifecycle, "get_user_binance_client", lambda session, user: exchange)
    result = asyncio.run(
        lifecycle.close_position(
            {"position_id": "position-1", "user_id": "user-1", "symbol": "BTCUSDT"}
        )
    )
    assert result["status"] == "RECONCILIATION_REQUIRED"
    assert not any(name == "market_sell" for name, _, _ in recorder.calls)
    assert recorder.updates[-1][2]["reconciliation_status"] == "UNKNOWN_ORDER"


def test_position_workflow_defines_stable_id_and_activity_boundary() -> None:
    assert (
        position_workflow.position_workflow_id("user-1", "position-1")
        == "position-user-1-position-1"
    )
    data = position_workflow.PositionWorkflowInput(
        user_id="user-1", position_id="position-1", symbol="BTCUSDT"
    )
    assert data.monitoring_interval_seconds == 60
    assert not hasattr(position_workflow, "SessionLocal")
    assert not hasattr(position_workflow, "get_user_binance_client")
