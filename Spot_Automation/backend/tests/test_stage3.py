import asyncio
from copy import deepcopy
from dataclasses import replace
from datetime import UTC, datetime, timedelta
from types import SimpleNamespace
from typing import Any
from uuid import NAMESPACE_URL, uuid5

import pytest

from app.core.config import Settings, get_settings
from app.features.market_analysis.service import analyze_snapshot
from app.features.market_data.types import MarketCandle
from app.features.trading.activities import trade_decision as decision_activity
from app.features.trading.strategy.decision import SetupInput, evaluate_setup
from app.features.trading.strategy.indicators import rsi
from app.features.trading.strategy.risk import (
    CostEstimate,
    entry_distance_valid,
    net_risk_reward,
    position_quantity,
    round_down_to_tick,
    stop_loss,
    take_profit,
)
from app.features.trading.strategy.types import Candle, SwingPoint, SymbolFilters

NOW = datetime.now(UTC).replace(microsecond=0) - timedelta(minutes=5)
FILTERS = SymbolFilters(0.01, 0.001, 0.01, 10)
COSTS = CostEstimate(0.001, 0.001, 0.0005, 0.0005)
VERSION = "market-analysis-v1"
MINUTES = {"4h": 240, "1h": 60, "15m": 15, "5m": 5}
CONTRACT_KEYS = {
    "symbol",
    "decision",
    "outcome",
    "decision_timestamp",
    "strategy_validation_results",
    "failed_conditions",
    "rejection_reason",
    "failed_condition",
    "signal_id",
    "strategy_rule_version",
    "analysis_version",
    "candle_timestamps",
    "direction",
    "planned_entry_price",
    "stop_loss",
    "take_profit",
    "expected_net_risk_reward",
    "entry_price",
    "risk_reward",
    "validation_results",
}


def rows(timeframe: str, count: int = 40) -> list[Candle]:
    step = timedelta(minutes=MINUTES[timeframe])
    last = NOW - step
    start = last - step * (count - 1)
    return [
        Candle(start + step * index, 99.0, 101.0, 98.0, 100.0, 1.0)
        for index in range(count)
    ]


def analysis() -> dict[str, dict[str, Any]]:
    reversal = (NOW - timedelta(minutes=30)).isoformat()
    breakout = (NOW - timedelta(minutes=15)).isoformat()
    return {
        "4h": {
            "analysis_version": VERSION,
            "ema_9": 110.0,
            "ema_21": 100.0,
            "rsi_14": 62.0,
            "market_structure": {
                "higher_high": True,
                "higher_low": True,
                "bullish": True,
                "classification": "BULLISH",
            },
            "latest_analyzed_candle_timestamp": (NOW - timedelta(minutes=240)).isoformat(),
        },
        "1h": {
            "analysis_version": VERSION,
            "ema_9": 103.0,
            "ema_21": 102.0,
            "rsi_14": 40.0,
            "rsi_14_previous": 38.0,
            "support_zone": {"low": 98.0, "high": 100.0},
            "support_reactions": 2,
            "rsi_recovery": True,
            "resistance_zones": [
                {
                    "kind": "RESISTANCE",
                    "low": 130.0,
                    "high": 134.0,
                    "reaction_count": 2,
                    "timestamps": [],
                }
            ],
            "latest_analyzed_candle_timestamp": (NOW - timedelta(minutes=60)).isoformat(),
        },
        "15m": {
            "analysis_version": VERSION,
            "reversal_pattern": {
                "index": 39,
                "timestamp": reversal,
                "high": 100.5,
                "low": 98.0,
                "close": 100.2,
            },
            "patterns": [
                {
                    "name": "HAMMER",
                    "timestamp": reversal,
                    "confirmation_status": "CONFIRMED_CLOSED",
                }
            ],
            "latest_analyzed_candle_timestamp": (NOW - timedelta(minutes=15)).isoformat(),
        },
        "5m": {
            "analysis_version": VERSION,
            "breakout_pattern": {
                "index": 39,
                "timestamp": breakout,
                "high": 101.0,
                "low": 99.5,
                "close": 101.2,
            },
            "setup_low": 98.5,
            "latest_analyzed_candle_timestamp": (NOW - timedelta(minutes=5)).isoformat(),
        },
    }


def setup(**overrides: Any) -> SetupInput:
    values: dict[str, Any] = {
        "symbol": "BTCUSDT",
        "candles_4h": rows("4h"),
        "candles_1h": rows("1h"),
        "candles_15m": rows("15m"),
        "candles_5m": rows("5m"),
        "ask": 101.0,
        "filters": FILTERS,
        "costs": COSTS,
        "now": NOW,
        "run_id": "run-1",
        "analysis": analysis(),
        "settings": get_settings(),
    }
    values.update(overrides)
    return SetupInput(**values)


def qualified_decision() -> Any:
    decision = evaluate_setup(setup())
    assert decision.decision == "QUALIFIED", decision.rejection_reason
    return decision


def test_qualified_setup_produces_full_stage3_contract() -> None:
    settings = get_settings()
    decision = qualified_decision()
    payload = decision.as_dict()
    assert CONTRACT_KEYS <= set(payload)
    assert payload["decision"] == payload["outcome"] == "QUALIFIED"
    assert payload["symbol"] == "BTCUSDT"
    assert payload["direction"] == "LONG"
    assert payload["failed_conditions"] == []
    assert payload["rejection_reason"] is None
    assert payload["failed_condition"] is None
    assert payload["strategy_rule_version"] == settings.strategy_rule_version
    assert payload["analysis_version"] == VERSION
    assert payload["planned_entry_price"] == payload["entry_price"] == 101.0
    assert payload["stop_loss"] == pytest.approx(98.39)
    assert payload["take_profit"] == 130.0
    assert payload["expected_net_risk_reward"] == payload["risk_reward"] > settings.min_risk_reward
    assert payload["strategy_validation_results"] == payload["validation_results"]
    assert all(payload["strategy_validation_results"].values())
    assert payload["candle_timestamps"]["breakout"] == (NOW - timedelta(minutes=15)).isoformat()
    assert payload["candle_timestamps"]["reversal"] == (NOW - timedelta(minutes=30)).isoformat()
    assert all(
        isinstance(value, str) for value in payload["candle_timestamps"].values()
    )
    assert payload["signal_id"] == str(
        uuid5(NAMESPACE_URL, f"BTCUSDT:{(NOW - timedelta(minutes=30)).isoformat()}")
    )


def set_path(data: dict[str, Any], path: tuple[str, ...], value: Any) -> None:
    target = data
    for key in path[:-1]:
        target = target[key]
    target[path[-1]] = value


@pytest.mark.parametrize(
    ("path", "value", "condition"),
    [
        (("4h", "ema_9"), 99.0, "4H_EMA_9_GT_EMA_21"),
        (("4h", "rsi_14"), 49.0, "4H_RSI_14_GT_50"),
        (("4h", "market_structure", "higher_low"), False, "4H_HIGHER_HIGHS_AND_HIGHER_LOWS"),
        (("1h", "support_reactions"), 1, "1H_TWO_SEPARATE_REACTIONS"),
        (("1h", "rsi_recovery"), False, "1H_RSI_RECOVERY"),
        (("1h", "ema_9"), 101.0, "1H_BEARISH_EMA_GAP"),
        (("1h", "rsi_14"), 34.0, "1H_BEARISH_RSI_DROP"),
        (("15m", "patterns"), [], "15M_HAMMER_OR_BULLISH_ENGULFING"),
        (("5m", "breakout_pattern"), None, "5M_CLOSE_ABOVE_REVERSAL_HIGH"),
        (("5m", "setup_low"), 102.0, "INVALID_STOP_LOSS"),
        (("1h", "resistance_zones"), [], "NO_TAKE_PROFIT"),
        (("1h", "resistance_zones"), [{"low": 105.0, "high": 106.0}], "NET_RR_BELOW_MIN"),
    ],
)
def test_failed_conditions_short_circuit(
    path: tuple[str, ...], value: Any, condition: str
) -> None:
    changed = analysis()
    set_path(changed, path, value)
    decision = evaluate_setup(setup(analysis=changed))
    payload = decision.as_dict()
    assert payload["decision"] == payload["outcome"] == "NOT_QUALIFIED"
    assert payload["direction"] is None
    assert payload["planned_entry_price"] is None
    assert payload["failed_condition"] == condition
    assert condition in payload["failed_conditions"]
    assert payload["rejection_reason"]
    assert not all(payload["strategy_validation_results"].values())


def test_missing_market_data_and_analysis_are_not_qualified() -> None:
    invalid = evaluate_setup(setup(candles_4h=[]))
    assert invalid.decision == "NOT_QUALIFIED"
    assert invalid.failed_condition == "No 4h candles returned."
    assert invalid.failed_conditions == ["No 4h candles returned."]

    missing = evaluate_setup(setup(analysis=None))
    assert missing.decision == "NOT_QUALIFIED"
    assert missing.failed_condition == "STAGE2_ANALYSIS_REQUIRED"


def test_bearish_filter_thresholds_are_configurable() -> None:
    settings = get_settings()
    gap = settings.bearish_ema_gap_pct / 100
    near = analysis()
    near["1h"]["ema_9"] = near["1h"]["ema_21"] * (1 - gap / 2)
    assert evaluate_setup(setup(analysis=near)).decision == "QUALIFIED"

    exact = analysis()
    exact["1h"]["ema_9"] = exact["1h"]["ema_21"] * (1 - gap)
    assert evaluate_setup(setup(analysis=exact)).failed_condition == "1H_BEARISH_EMA_GAP"

    drop = analysis()
    drop["1h"]["rsi_14"] = drop["1h"]["rsi_14_previous"] - settings.bearish_rsi_drop_points
    assert evaluate_setup(setup(analysis=drop)).failed_condition == "1H_BEARISH_RSI_DROP"


def test_breakout_window_link_and_expiry_are_enforced() -> None:
    linked = analysis()
    reversal = (NOW - timedelta(minutes=100)).isoformat()
    linked["15m"]["reversal_pattern"]["timestamp"] = reversal
    linked["15m"]["patterns"][0]["timestamp"] = reversal
    linked["5m"]["breakout_pattern"]["timestamp"] = (NOW - timedelta(minutes=85)).isoformat()
    expired = evaluate_setup(setup(analysis=linked))
    assert expired.failed_condition == "5M_CONFIRMATION_EXPIRED"

    unlinked = analysis()
    unlinked["5m"]["breakout_pattern"]["timestamp"] = (NOW + timedelta(minutes=20)).isoformat()
    assert (
        evaluate_setup(setup(analysis=unlinked)).failed_condition == "5M_BREAKOUT_LINK_INVALID"
    )


def test_entry_deviation_uses_configured_percentage() -> None:
    settings = get_settings()
    too_far = 101.0 * (1 + settings.max_entry_deviation_pct / 100) + 0.01
    decision = evaluate_setup(setup(ask=too_far))
    assert decision.failed_condition == "ENTRY_DEVIATION_EXCEEDED"

    acceptable = 101.0 * (1 + settings.max_entry_deviation_pct / 200)
    assert evaluate_setup(setup(ask=acceptable)).decision == "QUALIFIED"


def test_signal_id_is_stable_for_reversal_and_run_id_fallback() -> None:
    first = evaluate_setup(replace(setup(), run_id="other-run"))
    second = qualified_decision()
    assert first.signal_id == second.signal_id

    fallback = evaluate_setup(setup(analysis=None, now=NOW + timedelta(seconds=1)))
    fallback_second = evaluate_setup(setup(analysis=None, now=NOW + timedelta(seconds=2)))
    assert fallback.signal_id == fallback_second.signal_id


def test_stage2_summaries_expose_previous_rsi() -> None:
    timeframes = {"5m": 5, "15m": 15, "1h": 60, "4h": 240}
    candles = {
        timeframe: [
            MarketCandle(
                symbol="BTCUSDT",
                timeframe=timeframe,
                open_time=datetime(2026, 1, 1, tzinfo=UTC) + timedelta(minutes=index * minutes),
                close_time=datetime(2026, 1, 1, tzinfo=UTC)
                + timedelta(minutes=(index + 1) * minutes),
                open=100 + (index % 7) - 4,
                high=100 + (index % 7) - 3,
                low=100 + (index % 7) - 5,
                close=100 + (index % 7) - 4,
                volume=10,
                provider="coinmarketcap",
                provider_market_id="BTC",
                retrieved_at=datetime(2026, 1, 1, tzinfo=UTC),
            )
            for index in range(30)
        ]
        for timeframe, minutes in timeframes.items()
    }
    result = analyze_snapshot(
        {
            "symbol": "BTCUSDT",
            "data_ready": True,
            "data_status": {timeframe: "READY" for timeframe in timeframes},
            "candle_details": {timeframe: {} for timeframe in timeframes},
            "candles": candles,
        },
        Settings(),
    )
    for timeframe in ("1h", "4h"):
        closes = [candle.close for candle in candles[timeframe]]
        assert result["analysis"][timeframe]["rsi_14_previous"] == pytest.approx(
            rsi(closes, 14)[-2]
        )


def test_risk_helpers_accept_settings_and_equivalent_inputs() -> None:
    settings = get_settings()
    expected_buffer = max(2 * FILTERS.tick_size, settings.stop_loss_buffer_pct / 100 * 101.0)
    assert stop_loss(98.5, 101.0, FILTERS) == round_down_to_tick(98.5 - expected_buffer, 0.01)
    assert stop_loss(98.5, 101.0, FILTERS, buffer_pct=0.05) == round_down_to_tick(
        98.5 - 101.0 * 0.0005, 0.01
    )
    assert entry_distance_valid(101.0, 101.0) is True
    assert entry_distance_valid(103.0, 101.0) is False
    assert entry_distance_valid(100.0, 101.0, max_deviation_pct=2.0) is True

    zones = [{"low": 130.0, "high": 134.0}]
    points = [SwingPoint(0, NOW, 130.0), SwingPoint(1, NOW, 140.0)]
    assert take_profit(zones, 101.0) == take_profit(points, 101.0) == 130.0

    default_quantity = position_quantity(10000, 101.0, 95.0, COSTS, FILTERS)
    assert default_quantity == position_quantity(
        10000, 101.0, 95.0, COSTS, FILTERS, max_risk_pct=settings.risk_per_trade_pct / 100
    )
    assert net_risk_reward(101.0, 98.39, 130.0, COSTS) > settings.min_risk_reward


def test_decide_trade_activity_uses_stage2_analysis_and_binance_price(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    reference = "candles-ref"
    saved: dict[str, Any] = {}
    rows_by_timeframe = {timeframe: rows(timeframe) for timeframe in MINUTES}
    settings = get_settings()

    class FakeCache:
        def __init__(self, value: Any) -> None:
            self.value = value

        def get(self, key: str) -> Any:
            assert key == reference
            return self.value

    class FakeSession:
        def close(self) -> None:
            return None

    calls: list[str] = []

    def fake_client(session: Any, user_id: str) -> SimpleNamespace:
        calls.append(f"client:{user_id}")
        return SimpleNamespace(
            ask_price=lambda symbol: calls.append(f"ask:{symbol}") or 101.0,
            exchange_info=lambda symbol: calls.append(f"filters:{symbol}") or FILTERS,
        )

    def fake_save(session: Any, run_id: str, user_id: str, decision: dict[str, Any]) -> Any:
        saved.update(decision)
        return SimpleNamespace(id="decision-1")

    monkeypatch.setattr(decision_activity, "RedisCache", lambda value: FakeCache(
        {"candles": rows_by_timeframe}
    ))
    monkeypatch.setattr(decision_activity, "SessionLocal", FakeSession)
    monkeypatch.setattr(decision_activity, "get_user_binance_client", fake_client)
    monkeypatch.setattr(decision_activity, "save_decision", fake_save)
    monkeypatch.setattr(decision_activity, "get_settings", lambda: settings)

    payload = {
        "user_id": "user-1",
        "run_id": "run-1",
        "symbol": "BTCUSDT",
        "analysis": deepcopy(analysis()),
        "candles_ref": reference,
    }
    result = asyncio.run(decision_activity.decide_trade(payload))
    assert result["decision"] == result["outcome"] == "QUALIFIED"
    assert result["decision_id"] == "decision-1"
    assert result["symbol"] == "BTCUSDT"
    assert saved["decision"] == "QUALIFIED"
    assert saved["entry_price"] == 101.0
    assert saved["risk_reward"] == result["expected_net_risk_reward"]
    assert "ask:BTCUSDT" in calls and "filters:BTCUSDT" in calls


def test_decide_trade_activity_persists_not_qualified(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    saved: dict[str, Any] = {}
    rows_by_timeframe = {timeframe: rows(timeframe) for timeframe in MINUTES}
    changed = analysis()
    changed["4h"]["rsi_14"] = 49.0

    class FakeCache:
        def get(self, key: str) -> Any:
            return {"candles": rows_by_timeframe}

    class FakeSession:
        def close(self) -> None:
            return None

    def fake_save(session: Any, run_id: str, user_id: str, decision: dict[str, Any]) -> Any:
        saved.update(decision)
        return SimpleNamespace(id="decision-2")

    monkeypatch.setattr(decision_activity, "RedisCache", lambda value: FakeCache())
    monkeypatch.setattr(decision_activity, "SessionLocal", FakeSession)
    monkeypatch.setattr(
        decision_activity,
        "get_user_binance_client",
        lambda session, user_id: SimpleNamespace(
            ask_price=lambda symbol: 101.0, exchange_info=lambda symbol: FILTERS
        ),
    )
    monkeypatch.setattr(decision_activity, "save_decision", fake_save)

    payload = {
        "user_id": "user-1",
        "run_id": "run-1",
        "symbol": "BTCUSDT",
        "analysis": changed,
        "candles_ref": "ref",
    }
    result = asyncio.run(decision_activity.decide_trade(payload))
    assert result["decision"] == result["outcome"] == "NOT_QUALIFIED"
    assert result["failed_condition"] == "4H_RSI_14_GT_50"
    assert result["decision_id"] == "decision-2"
    assert saved["decision"] == "NOT_QUALIFIED"
