import math
from dataclasses import dataclass
from typing import Any, cast

from app.core.config import get_settings
from app.features.trading.strategy.errors import RejectedSetup
from app.features.trading.strategy.support import nearest_resistance
from app.features.trading.strategy.types import SwingPoint, SymbolFilters

ENTRY_DISTANCE_PCT = get_settings().max_entry_deviation_pct
BUFFER_PCT = get_settings().stop_loss_buffer_pct
MIN_NET_RR = get_settings().min_risk_reward


@dataclass(frozen=True)
class CostEstimate:
    entry_fee: float
    exit_fee: float
    entry_slippage: float
    exit_slippage: float


def _number(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def entry_distance_valid(
    ask: float, breakout_high: float, max_deviation_pct: float | None = None
) -> bool:
    pct = get_settings().max_entry_deviation_pct if max_deviation_pct is None else max_deviation_pct
    if breakout_high <= 0 or not math.isfinite(ask):
        return False
    return abs(ask - breakout_high) <= breakout_high * (pct / 100) + 1e-12


def round_down_to_tick(price: float, tick_size: float) -> float:
    if tick_size <= 0:
        raise RejectedSetup("INVALID_SYMBOL_FILTERS", "Tick size is invalid.")
    steps = math.floor(price / tick_size + 1e-9)
    return round(steps * tick_size, 10)


def stop_loss(
    setup_low: float, entry: float, filters: SymbolFilters, buffer_pct: float | None = None
) -> float:
    pct = get_settings().stop_loss_buffer_pct if buffer_pct is None else buffer_pct
    buffer = max(2 * filters.tick_size, (pct / 100) * entry)
    stop = round_down_to_tick(setup_low - buffer, filters.tick_size)
    if stop <= 0 or stop < filters.min_price or stop >= entry:
        raise RejectedSetup("INVALID_STOP_LOSS", "Stop Loss is invalid.")
    return stop


def take_profit(
    swing_highs_or_zones: list[SwingPoint] | list[dict[str, Any]],
    entry: float,
    max_spread_pct: float | None = None,
) -> float:
    items = swing_highs_or_zones
    if items and isinstance(items[0], dict):
        candidates: list[float] = []
        for item in cast(list[dict[str, Any]], items):
            low = _number(item.get("low", item.get("price")))
            high = _number(item.get("high"))
            if low is None or low <= entry or (high is not None and high < low):
                continue
            candidates.append(low)
        if not candidates:
            raise RejectedSetup("NO_TAKE_PROFIT", "Take Profit is unavailable or invalid.")
        return round(min(candidates), 10)
    pct = (
        get_settings().market_data_zone_tolerance_pct if max_spread_pct is None else max_spread_pct
    )
    zone = nearest_resistance(cast(list[SwingPoint], items), entry, pct)
    if zone is None:
        raise RejectedSetup("NO_TAKE_PROFIT", "Take Profit is unavailable or invalid.")
    return round(zone.low, 10)


def position_quantity(
    equity: float,
    entry: float,
    stop: float,
    costs: CostEstimate | None,
    filters: SymbolFilters,
    max_risk_pct: float | None = None,
    max_notional_pct: float = 0.10,
) -> float:
    if costs is None:
        raise RejectedSetup("INVALID_STOP_LOSS", "Stop Loss is invalid.")
    risk_pct = get_settings().risk_per_trade_pct / 100 if max_risk_pct is None else max_risk_pct
    entry_factor = 1 + costs.entry_fee + costs.entry_slippage
    exit_factor = 1 - costs.exit_fee - costs.exit_slippage
    net_loss = entry * entry_factor - stop * exit_factor
    if (
        not all(math.isfinite(value) for value in (equity, entry, stop, net_loss))
        or entry <= 0
        or stop <= 0
        or stop >= entry
        or equity <= 0
        or entry_factor <= 0
        or exit_factor <= 0
        or net_loss <= 0
        or min(costs.entry_fee, costs.exit_fee, costs.entry_slippage, costs.exit_slippage) < 0
    ):
        raise RejectedSetup("INVALID_STOP_LOSS", "Stop Loss is invalid.")
    quantity = min(
        equity * risk_pct / net_loss,
        equity * max_notional_pct / (entry * entry_factor),
    )
    quantity = round_down_to_tick(quantity, filters.step_size)
    if quantity <= 0 or quantity * entry < filters.min_notional:
        return 0.0
    return quantity


def net_risk_reward(entry: float, stop: float, target: float, costs: CostEstimate | None) -> float:
    if costs is None:
        raise RejectedSetup("UNKNOWN_COSTS", "Trading costs cannot be determined.")
    exit_factor = 1 - costs.exit_fee - costs.exit_slippage
    if (
        exit_factor <= 0
        or min(costs.entry_fee, costs.exit_fee, costs.entry_slippage, costs.exit_slippage) < 0
    ):
        raise RejectedSetup("UNKNOWN_COSTS", "Trading costs cannot be determined.")
    entry_cost = entry * (1 + costs.entry_fee + costs.entry_slippage)
    net_profit = target * exit_factor - entry_cost
    net_loss = entry_cost - stop * exit_factor
    if net_loss <= 0:
        raise RejectedSetup("INVALID_STOP_LOSS", "Stop Loss is invalid.")
    return net_profit / net_loss
