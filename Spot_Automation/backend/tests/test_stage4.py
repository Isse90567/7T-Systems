import asyncio
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from typing import Any
from uuid import NAMESPACE_URL, uuid5

import pytest

from app.core.config import Settings, get_settings
from app.features.trading.activities import final_decision as final_activity
from app.features.trading.decision_engine import AccountState, build_final_decisions
from app.features.trading.strategy.risk import CostEstimate, net_risk_reward
from app.features.trading.strategy.types import SymbolFilters
from app.infrastructure.binance.errors import ExchangeError

NOW = datetime(2026, 1, 1, tzinfo=UTC)
FILTERS = SymbolFilters(0.01, 0.001, 0.01, 5.0)
COSTS = CostEstimate(0.001, 0.001, 0.0005, 0.0005)
SETTINGS = get_settings()
FINAL_KEYS = {
    "decision_stage",
    "decision",
    "outcome",
    "symbol",
    "rank",
    "decision_timestamp",
    "decision_rule_version",
    "strategy_rule_version",
    "strategy_signal_id",
    "strategy_decision_id",
    "signal_id",
    "strategy_validation_results",
    "failed_conditions",
    "rejection_reason",
    "failed_condition",
    "entry_price",
    "planned_entry_price",
    "stop_loss",
    "take_profit",
    "expected_net_risk_reward",
    "net_risk_reward",
    "approved_quantity",
    "allocated_capital",
    "risk_amount",
    "estimated_fees",
    "direction",
    "decision_inputs",
}


def qualification(
    symbol: str = "BTCUSDT",
    *,
    run_id: str = "run-1",
    signal_id: str | None = None,
    decision: str = "QUALIFIED",
    planned: float = 101.0,
    stop: float = 98.39,
    target: float = 130.0,
    rr: float = 9.0,
    breakout_minutes: int = 3,
    decision_inputs: dict[str, Any] | None = None,
) -> dict[str, Any]:
    validations = {
        "market_data_valid": True,
        "trend_4h": True,
        "support_zone_1h": True,
        "support_reactions_1h": True,
        "entry_distance": True,
    }
    qualified = decision == "QUALIFIED"
    return {
        "symbol": symbol,
        "decision": decision,
        "outcome": decision,
        "decision_timestamp": NOW.isoformat(),
        "strategy_validation_results": dict(validations),
        "validation_results": dict(validations),
        "failed_conditions": [] if qualified else ["4H_RSI_14_GT_50"],
        "rejection_reason": None if qualified else "4H bearish trend.",
        "failed_condition": None if qualified else "4H_RSI_14_GT_50",
        "signal_id": signal_id or f"strategy-{symbol}-{run_id}",
        "strategy_rule_version": SETTINGS.strategy_rule_version,
        "analysis_version": "market-analysis-v1",
        "candle_timestamps": {
            "breakout": (NOW - timedelta(minutes=breakout_minutes)).isoformat(),
            "5m": NOW.isoformat(),
        },
        "direction": "LONG",
        "planned_entry_price": planned,
        "entry_price": planned,
        "stop_loss": stop,
        "take_profit": target,
        "expected_net_risk_reward": rr,
        "net_risk_reward": rr,
        "risk_reward": rr,
        "decision_id": f"stage3-{symbol}-{run_id}",
        "run_id": run_id,
        "decision_inputs": decision_inputs or {},
    }


def account(
    symbols: tuple[str, ...] = ("BTCUSDT",),
    *,
    equity: float = 10000.0,
    available: float = 10000.0,
    prices: dict[str, float] | None = None,
    positions: list[dict[str, Any]] | None = None,
    pending_orders: list[dict[str, Any]] | None = None,
    filters: dict[str, SymbolFilters] | None = None,
) -> AccountState:
    values = prices if prices is not None else {symbol: 101.0 for symbol in symbols}
    return AccountState(
        equity_usdt=equity,
        available_usdt=available,
        positions=positions or [],
        pending_orders=pending_orders or [],
        prices=values,
        filters=filters or {symbol: FILTERS for symbol in values},
        costs=COSTS,
    )


def only(qualifications: list[dict[str, Any]], state: AccountState, settings: Settings = SETTINGS):
    decisions = build_final_decisions(qualifications, state, settings, NOW)
    assert len(decisions) == 1
    return decisions[0]


def test_only_qualified_setups_can_buy() -> None:
    decisions = build_final_decisions(
        [
            qualification("BTCUSDT"),
            qualification("ETHUSDT", decision="NOT_QUALIFIED"),
        ],
        account(("BTCUSDT", "ETHUSDT")),
        SETTINGS,
        NOW,
    )
    assert [(item["symbol"], item["decision"]) for item in decisions] == [
        ("BTCUSDT", "BUY"),
        ("ETHUSDT", "NO_TRADE"),
    ]
    assert decisions[0]["rank"] == 1
    assert decisions[1]["rank"] is None
    assert decisions[1]["failed_condition"] == "NOT_QUALIFIED"
    assert "4H_RSI_14_GT_50" in decisions[1]["failed_conditions"]


def test_ranking_follows_configurable_weights() -> None:
    qualifications = [
        qualification(
            "BTCUSDT",
            decision_inputs={"analysis_score": {"score": 90.0}},
            rr=2.1,
        ),
        qualification(
            "ETHUSDT",
            decision_inputs={"analysis_score": {"score": 10.0}},
            rr=5.0,
        ),
    ]
    state = account(("BTCUSDT", "ETHUSDT"))
    quality_settings = SETTINGS.model_copy(
        update={"ranking_weights": "quality:1,risk_reward:0,entry_distance:0,freshness:0,support:0"}
    )
    rr_settings = SETTINGS.model_copy(
        update={"ranking_weights": "quality:0,risk_reward:1,entry_distance:0,freshness:0,support:0"}
    )
    quality_order = build_final_decisions(qualifications, state, quality_settings, NOW)
    rr_order = build_final_decisions(qualifications, state, rr_settings, NOW)
    assert [item["symbol"] for item in quality_order] == ["BTCUSDT", "ETHUSDT"]
    assert [item["symbol"] for item in rr_order] == ["ETHUSDT", "BTCUSDT"]
    assert [item["rank"] for item in quality_order] == [1, 2]
    assert quality_order[0]["decision_inputs"]["ranking_weights"]["quality"] == 1.0
    assert quality_order[0]["decision_inputs"]["evidence"]["quality"] == pytest.approx(0.9)


def test_rank_does_not_override_risk_rules() -> None:
    state = account(prices={"BTCUSDT": 103.0, "ETHUSDT": 101.0})
    decisions = build_final_decisions(
        [
            qualification("BTCUSDT", decision_inputs={"analysis_score": {"score": 100.0}}),
            qualification("ETHUSDT", decision_inputs={"analysis_score": {"score": 0.01}}),
        ],
        state,
        SETTINGS,
        NOW,
    )
    assert [(item["symbol"], item["rank"]) for item in decisions] == [
        ("ETHUSDT", 2),
        ("BTCUSDT", 1),
    ]
    assert [item["decision"] for item in decisions] == ["BUY", "NO_TRADE"]
    assert decisions[1]["failed_condition"] == "ENTRY_DEVIATION_EXCEEDED"


def test_duplicate_symbol_and_signal_are_rejected() -> None:
    state = account(("BTCUSDT", "ETHUSDT"))
    duplicate_symbol = build_final_decisions(
        [qualification("BTCUSDT", signal_id="s1"), qualification("BTCUSDT", signal_id="s2")],
        state,
        SETTINGS,
        NOW,
    )
    assert [item["decision"] for item in duplicate_symbol] == ["BUY", "NO_TRADE"]
    assert duplicate_symbol[1]["failed_condition"] == "DUPLICATE_SYMBOL"

    duplicate_signal = build_final_decisions(
        [qualification("BTCUSDT", signal_id="same"), qualification("ETHUSDT", signal_id="same")],
        state,
        SETTINGS,
        NOW,
    )
    assert [item["decision"] for item in duplicate_signal] == ["BUY", "NO_TRADE"]
    assert duplicate_signal[1]["failed_condition"] == "DUPLICATE_STRATEGY_SIGNAL"


def test_exposure_position_limit_risk_and_balance_rejections() -> None:
    position = {
        "symbol": "SOLUSDT",
        "position_status": "OPEN",
        "entry_price": 100.0,
        "stop_loss": 97.0,
        "current_quantity": 1.0,
    }
    same_pair = only(
        [qualification()],
        account(positions=[{**position, "symbol": "BTCUSDT"}]),
    )
    assert same_pair["failed_condition"] == "SAME_PAIR_EXPOSURE"

    limit_settings = SETTINGS.model_copy(update={"max_open_positions": 3})
    count_rejected = only(
        [qualification()],
        account(
            positions=[
                {**position, "symbol": symbol}
                for symbol in ("SOLUSDT", "LINKUSDT", "LTCUSDT")
            ]
        ),
        limit_settings,
    )
    assert count_rejected["failed_condition"] == "MAX_OPEN_POSITIONS_EXCEEDED"

    pending = {
        "symbol": "SOLUSDT",
        "side": "BUY",
        "status": "NEW",
        "origQty": 100.0,
        "price": 100.0,
        "stopLoss": 97.0,
    }
    one_position_settings = SETTINGS.model_copy(update={"max_open_positions": 1})
    pending_rejected = only(
        [qualification()],
        account(positions=[], pending_orders=[pending]),
        one_position_settings,
    )
    assert pending_rejected["failed_condition"] == "MAX_OPEN_POSITIONS_EXCEEDED"
    assert pending_rejected["decision_inputs"]["account"]["pending_orders"] == [pending]

    risk_settings = SETTINGS.model_copy(update={"max_open_positions": 10})
    risky_positions = [
        {
            "symbol": symbol,
            "position_status": "OPEN",
            "risk_amount": 100.0,
        }
        for symbol in ("SOLUSDT", "LINKUSDT")
    ]
    risk_rejected = only(
        [qualification()],
        account(positions=risky_positions),
        risk_settings,
    )
    assert risk_rejected["failed_condition"] == "MAX_OPEN_RISK_EXCEEDED"

    balance_rejected = only([qualification()], account(available=0.0))
    assert balance_rejected["failed_condition"] == "INSUFFICIENT_BALANCE"


def test_price_deviation_missing_price_and_no_qualifications() -> None:
    deviating = only([qualification()], account(prices={"BTCUSDT": 103.0}))
    assert deviating["failed_condition"] == "ENTRY_DEVIATION_EXCEEDED"

    missing = only([qualification()], account(prices={}))
    assert missing["failed_condition"] == "EXECUTABLE_PRICE_UNAVAILABLE"

    assert build_final_decisions([], account(), SETTINGS, NOW) == []


def test_signal_ids_are_stable_per_run_and_symbol() -> None:
    first = only([qualification()], account())
    second = only([qualification()], account())
    other_run = only([qualification(run_id="run-2")], account())
    assert first["signal_id"] == second["signal_id"] == str(
        uuid5(NAMESPACE_URL, "run-1:BTCUSDT")
    )
    assert first["strategy_signal_id"] == "strategy-BTCUSDT-run-1"
    assert other_run["signal_id"] != first["signal_id"]


def test_full_final_decision_contract() -> None:
    decision = only([qualification()], account())
    assert FINAL_KEYS <= set(decision)
    assert decision["decision_stage"] == "FINAL"
    assert decision["decision"] == decision["outcome"] == "BUY"
    assert decision["symbol"] == "BTCUSDT"
    assert decision["decision_timestamp"] == NOW.isoformat()
    assert decision["decision_rule_version"] == SETTINGS.decision_rule_version
    assert decision["strategy_rule_version"] == SETTINGS.strategy_rule_version
    assert decision["strategy_decision_id"] == "stage3-BTCUSDT-run-1"
    assert decision["entry_price"] == decision["planned_entry_price"] == 101.0
    assert decision["stop_loss"] == 98.39
    assert decision["take_profit"] == 130.0
    assert decision["net_risk_reward"] == pytest.approx(
        net_risk_reward(101.0, 98.39, 130.0, COSTS)
    )
    assert decision["expected_net_risk_reward"] == 9.0
    assert decision["direction"] == "LONG"
    assert decision["failed_conditions"] == []
    assert decision["rejection_reason"] is None
    assert decision["approved_quantity"] > 0
    assert decision["allocated_capital"] == pytest.approx(
        decision["approved_quantity"] * 101.0 * 1.0015
    )
    assert decision["estimated_fees"] == pytest.approx(
        decision["approved_quantity"] * 101.0 * 0.001
    )
    assert decision["risk_amount"] == pytest.approx(
        decision["approved_quantity"] * (101.0 - 98.39)
    )
    assert decision["decision_inputs"]["account"]["equity_usdt"] == 10000.0
    assert decision["decision_inputs"]["account"]["costs"]["entry_fee"] == 0.001
    assert decision["decision_inputs"]["evidence"]["support"] == 1.0


def test_finalize_trade_decisions_activity_with_mocks(monkeypatch: pytest.MonkeyPatch) -> None:
    saved: list[dict[str, Any]] = []
    session = SimpleNamespace(close=lambda: None)

    class FakeClient:
        def account_equity_usdt(self) -> float:
            return 10000.0

        def available_usdt(self) -> float:
            return 10000.0

        def open_orders(self) -> list[dict[str, Any]]:
            raise ExchangeError("orders unavailable")

        def ask_price(self, symbol: str) -> float:
            if symbol == "BADUSDT":
                raise ExchangeError("price unavailable")
            return 101.0

        def exchange_info(self, symbol: str) -> SymbolFilters:
            return FILTERS

    monkeypatch.setattr(final_activity, "SessionLocal", lambda: session)
    monkeypatch.setattr(
        final_activity,
        "get_user_binance_client",
        lambda session, user_id: FakeClient(),
    )
    monkeypatch.setattr(
        final_activity.repositories,
        "list_open_positions",
        lambda db, user_id: [],
        raising=False,
    )

    def fake_save(db: Any, run_id: str, user_id: str, decision: dict[str, Any]) -> Any:
        saved.append(dict(decision))
        return SimpleNamespace(id=f"decision-{len(saved)}")

    monkeypatch.setattr(final_activity, "save_decision", fake_save)
    payload = {
        "user_id": "user-1",
        "run_id": "run-1",
        "qualifications": [
            qualification("BTCUSDT"),
            qualification("BADUSDT"),
            qualification("ETHUSDT", decision="NOT_QUALIFIED"),
        ],
    }
    result = asyncio.run(final_activity.finalize_trade_decisions(payload))
    assert set(result) == {"decisions", "buy_count", "no_trade_count"}
    assert result["buy_count"] == 1
    assert result["no_trade_count"] == 2
    decisions = result["decisions"]
    assert [item["decision"] for item in decisions] == ["BUY", "NO_TRADE", "NO_TRADE"]
    assert [item["symbol"] for item in decisions] == ["BTCUSDT", "BADUSDT", "ETHUSDT"]
    assert decisions[0]["decision_id"] == "decision-1"
    assert decisions[0]["user_id"] == "user-1"
    assert decisions[0]["run_id"] == "run-1"
    assert decisions[1]["failed_condition"] == "EXECUTABLE_PRICE_UNAVAILABLE"
    assert decisions[2]["failed_condition"] == "NOT_QUALIFIED"
    assert all(
        item["decision_inputs"]["account"]["errors"]["open_orders"] == "orders unavailable"
        for item in decisions
    )
    assert all(item["signal_id"] for item in decisions)
    assert len(saved) == 3
    assert saved[0]["decision"] == "BUY"
