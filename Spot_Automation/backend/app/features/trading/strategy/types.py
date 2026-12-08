from dataclasses import dataclass
from datetime import datetime
from math import inf


@dataclass(frozen=True)
class Candle:
    timestamp: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float


@dataclass(frozen=True)
class SwingPoint:
    index: int
    timestamp: datetime
    price: float


@dataclass(frozen=True)
class SupportZone:
    low: float
    high: float
    swing_lows: tuple[SwingPoint, ...]


@dataclass(frozen=True)
class ResistanceZone:
    low: float
    high: float
    swing_highs: tuple[SwingPoint, ...]


@dataclass(frozen=True)
class SymbolFilters:
    tick_size: float
    step_size: float
    min_price: float
    min_notional: float
    status: str = "TRADING"
    is_spot_trading: bool = True
    max_qty: float = inf
    max_notional: float = inf
