from datetime import datetime

from app.features.trading.strategy.types import Candle


def serialize_candles(candles: list[Candle]) -> list[dict]:
    return [
        {
            "timestamp": candle.timestamp.isoformat(),
            "open": candle.open,
            "high": candle.high,
            "low": candle.low,
            "close": candle.close,
            "volume": candle.volume,
        }
        for candle in candles
    ]


def deserialize_candles(rows: list[dict]) -> list[Candle]:
    return [
        Candle(
            timestamp=datetime.fromisoformat(row["timestamp"]),
            open=float(row["open"]),
            high=float(row["high"]),
            low=float(row["low"]),
            close=float(row["close"]),
            volume=float(row["volume"]),
        )
        for row in rows
    ]
