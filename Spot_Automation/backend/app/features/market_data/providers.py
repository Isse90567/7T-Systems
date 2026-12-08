from datetime import UTC, datetime, timedelta

from app.core.config import get_settings
from app.features.market_data.types import MarketCandle, MarketDataProvider
from app.features.trading.strategy.types import Candle
from app.infrastructure.coinmarketcap.client import INTERVAL_MINUTES, CoinMarketCapClient
from app.infrastructure.coinmarketcap.errors import MarketDataProviderError


def to_strategy_candle(candle: MarketCandle) -> Candle:
    return Candle(
        candle.open_time,
        candle.open,
        candle.high,
        candle.low,
        candle.close,
        candle.volume,
    )


class CoinMarketCapProvider:
    name = "coinmarketcap"

    def __init__(self, client: CoinMarketCapClient | None = None) -> None:
        self.client = client or CoinMarketCapClient()

    def fetch_ohlcv(self, symbol: str, timeframe: str, count: int) -> list[MarketCandle]:
        if timeframe not in INTERVAL_MINUTES:
            raise MarketDataProviderError(f"Unsupported timeframe: {timeframe}")
        fetched_at = datetime.now(UTC)
        interval = timedelta(minutes=INTERVAL_MINUTES[timeframe])
        rows = self.client.fetch_ohlcv(symbol, timeframe, count)
        return [
            MarketCandle(
                symbol=symbol,
                timeframe=timeframe,
                open_time=row.timestamp,
                close_time=row.timestamp + interval,
                open=row.open,
                high=row.high,
                low=row.low,
                close=row.close,
                volume=row.volume,
                provider=self.name,
                provider_market_id=self.client.symbol_map.get(symbol, symbol),
                retrieved_at=fetched_at,
            )
            for row in rows
        ]


def build_provider(name: str | None = None) -> MarketDataProvider:
    provider_name = name or get_settings().market_data_provider
    if provider_name == "coinmarketcap":
        return CoinMarketCapProvider()
    raise MarketDataProviderError(f"Unsupported market data provider: {provider_name}")
