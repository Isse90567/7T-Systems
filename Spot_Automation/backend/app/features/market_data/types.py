from dataclasses import dataclass
from datetime import datetime
from typing import Protocol


@dataclass(frozen=True)
class MarketCandle:
    symbol: str
    timeframe: str
    open_time: datetime
    close_time: datetime
    open: float
    high: float
    low: float
    close: float
    volume: float
    provider: str
    provider_market_id: str
    retrieved_at: datetime
    is_closed: bool = True
    validation_status: str = "VALID"


class MarketDataProvider(Protocol):
    name: str

    def fetch_ohlcv(
        self, symbol: str, timeframe: str, count: int
    ) -> list[MarketCandle]:
        ...
