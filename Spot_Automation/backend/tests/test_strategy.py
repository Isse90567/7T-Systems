from datetime import UTC, datetime, timedelta

import pytest

from app.features.automation.services import AutomationService
from app.features.trading.strategy.breakout import next_breakout
from app.features.trading.strategy.decision import SetupInput, evaluate_setup
from app.features.trading.strategy.errors import RejectedSetup
from app.features.trading.strategy.reversal import is_reversal
from app.features.trading.strategy.risk import CostEstimate, net_risk_reward
from app.features.trading.strategy.support import count_support_reactions
from app.features.trading.strategy.types import Candle, SupportZone, SymbolFilters


def candle(index: int, minutes: int, price: float) -> Candle:
    start = datetime(2026, 1, 1, tzinfo=UTC) + timedelta(minutes=index * minutes)
    return Candle(start, price - 1, price + 1, price - 1, price, 10)


def test_invalid_market_data_returns_rejection_with_stable_signal_id() -> None:
    now = datetime(2026, 1, 2, tzinfo=UTC)
    setup = SetupInput(
        symbol="BTCUSDT",
        candles_4h=[],
        candles_1h=[],
        candles_15m=[],
        candles_5m=[],
        ask=100.0,
        filters=SymbolFilters(0.01, 0.001, 0.01, 10),
        costs=CostEstimate(0.001, 0.001, 0.0005, 0.0005),
        now=now,
    )
    first = evaluate_setup(setup)
    second = evaluate_setup(setup)
    payload = first.as_dict()
    assert first.decision == "NOT_QUALIFIED"
    assert payload["decision"] == payload["outcome"] == "NOT_QUALIFIED"
    assert payload["failed_conditions"] == ["No 4h candles returned."]
    assert first.rejection_reason == "Market data validation failed."
    assert first.failed_condition == "No 4h candles returned."
    assert first.signal_id == second.signal_id


def test_hammer_reversal_and_breakout_are_detected() -> None:
    zone = SupportZone(98.0, 100.0, ())
    hammer = Candle(
        datetime(2026, 1, 1, 0, 15, tzinfo=UTC),
        100.0,
        100.5,
        90.0,
        99.5,
        10,
    )
    assert is_reversal([hammer], 0, zone) is False
    candles = [hammer]
    assert is_reversal(candles, 0, zone) is False

    prior = candle(0, 15, 100.0)
    candles = [prior, hammer]
    assert is_reversal(candles, 1, zone) is True

    breakout = Candle(datetime(2026, 1, 1, 0, 30, tzinfo=UTC), 100.0, 102.0, 100.0, 101.0, 10)
    assert next_breakout([hammer, breakout], hammer, hammer.high) == breakout


def test_support_reactions_count_separate_touches() -> None:
    zone = SupportZone(98.0, 100.0, ())
    candles = [
        candle(0, 60, 105),
        Candle(datetime(2026, 1, 1, 1, tzinfo=UTC), 101, 101, 99, 100, 10),
        candle(2, 60, 110),
        Candle(datetime(2026, 1, 1, 3, tzinfo=UTC), 101, 101, 99, 100, 10),
        candle(4, 60, 110),
        Candle(datetime(2026, 1, 1, 5, tzinfo=UTC), 101, 101, 99, 100, 10),
    ]
    assert count_support_reactions(candles, zone, 1.0) == 2


def test_net_risk_reward_requires_costs_and_measures_net_values() -> None:
    costs = CostEstimate(0.001, 0.001, 0.0005, 0.0005)
    assert net_risk_reward(100, 90, 130, costs) == pytest.approx(2.8833252309188255)
    with pytest.raises(RejectedSetup):
        net_risk_reward(100, 90, 130, None)


def test_next_boundary_advances_to_next_twenty_minute_mark() -> None:
    now = datetime(2026, 1, 1, 0, 7, 30, tzinfo=UTC)
    assert AutomationService._next_boundary(now) == datetime(2026, 1, 1, 0, 20, tzinfo=UTC)
