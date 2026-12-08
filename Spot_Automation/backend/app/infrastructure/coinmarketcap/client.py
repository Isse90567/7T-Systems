from datetime import UTC, datetime, timedelta

import httpx

from app.core.config import Settings, get_settings, parse_symbol_map
from app.features.trading.strategy.types import Candle
from app.infrastructure.coinmarketcap.errors import MarketDataProviderError

INTERVAL_MINUTES = {"5m": 5, "15m": 15, "1h": 60, "4h": 240}
DEFAULT_SYMBOL_MAP = {
    "BTCUSDT": "BTC",
    "ETHUSDT": "ETH",
    "BNBUSDT": "BNB",
    "SOLUSDT": "SOL",
    "XRPUSDT": "XRP",
    "HYPEUSDT": "HYPE",
    "LINKUSDT": "LINK",
    "LTCUSDT": "LTC",
    "TRXUSDT": "TRX",
}


def parse_timestamp(value: object) -> datetime:
    text = str(value).replace("Z", "+00:00")
    parsed = datetime.fromisoformat(text)
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def parse_candles(payload: dict, timeframe: str, now: datetime) -> list[Candle]:
    data = payload.get("data")
    if isinstance(data, dict):
        data = next(iter(data.values()), None)
    if isinstance(data, dict):
        data = data.get("quotes", data.get("candles", []))

    rows = data if isinstance(data, list) else []
    if not rows:
        raise MarketDataProviderError("CoinMarketCap returned no OHLCV rows.")

    interval = timedelta(minutes=INTERVAL_MINUTES[timeframe])
    candles: list[Candle] = []
    for row in rows:
        if isinstance(row, list):
            if len(row) < 6:
                raise MarketDataProviderError("Malformed compact OHLCV row.")
            timestamp, open_price, high, low, close, volume = row[:6]
        elif isinstance(row, dict):
            quote = row.get("quote", {})
            usd = quote.get("USD", {}) if isinstance(quote, dict) else {}
            source = {**row, **usd}
            timestamp = source.get("time_open") or source.get("timestamp")
            open_price = source.get("open")
            high = source.get("high")
            low = source.get("low")
            close = source.get("close")
            volume = source.get("volume", 0)
        else:
            raise MarketDataProviderError("Malformed OHLCV row.")

        if timestamp is None:
            raise MarketDataProviderError("OHLCV row has no timestamp.")
        candle_time = parse_timestamp(timestamp)
        if candle_time + interval > now:
            continue
        try:
            candles.append(
                Candle(
                    timestamp=candle_time,
                    open=float(open_price),
                    high=float(high),
                    low=float(low),
                    close=float(close),
                    volume=float(volume or 0),
                )
            )
        except (TypeError, ValueError) as exc:
            raise MarketDataProviderError("OHLCV row has invalid values.") from exc
    return candles


class CoinMarketCapClient:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.symbol_map = (
            parse_symbol_map(self.settings.market_data_symbol_map) or DEFAULT_SYMBOL_MAP
        )

    def fetch_ohlcv(self, symbol: str, timeframe: str, count: int = 120) -> list[Candle]:
        if symbol not in self.symbol_map or timeframe not in INTERVAL_MINUTES:
            raise MarketDataProviderError(f"Unsupported symbol or timeframe: {symbol}/{timeframe}")
        if not self.settings.coinmarketcap_api_key:
            raise MarketDataProviderError("CoinMarketCap API key is not configured.")

        now = datetime.now(UTC)
        params: dict[str, str | int] = {
            "symbol": self.symbol_map[symbol],
            "interval": timeframe,
            "count": count + 1,
            "convert": "USD",
        }
        url = f"{self.settings.coinmarketcap_base_url}/v5/cryptocurrency/ohlcv/historical"
        try:
            response = httpx.get(
                url,
                params=params,
                headers={
                    "Accept": "application/json",
                    "X-CMC_PRO_API_KEY": self.settings.coinmarketcap_api_key,
                },
                timeout=15,
            )
            response.raise_for_status()
            payload = response.json()
        except (httpx.HTTPError, ValueError) as exc:
            raise MarketDataProviderError(f"CoinMarketCap request failed: {exc}") from exc

        status = payload.get("status", {})
        if str(status.get("error_code", "0")) != "0":
            raise MarketDataProviderError(f"CoinMarketCap error: {status.get('error_message')}")
        return parse_candles(payload, timeframe, now)
