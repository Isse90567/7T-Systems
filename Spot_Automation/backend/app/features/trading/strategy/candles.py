from datetime import UTC, datetime, timedelta

from app.features.trading.strategy.errors import DataValidationError
from app.features.trading.strategy.types import Candle

INTERVAL_MINUTES = {"5m": 5, "15m": 15, "1h": 60, "4h": 240}


def validate_candles(
    candles: list[Candle],
    timeframe: str,
    now: datetime | None = None,
    max_stale_intervals: int = 3,
) -> list[Candle]:
    if timeframe not in INTERVAL_MINUTES:
        raise DataValidationError(f"Unsupported timeframe: {timeframe}")
    if not candles:
        raise DataValidationError(f"No {timeframe} candles returned.")

    interval = timedelta(minutes=INTERVAL_MINUTES[timeframe])
    reference = now or datetime.now(UTC)
    if reference.tzinfo is None:
        raise DataValidationError("Reference time must use UTC.")

    previous: datetime | None = None
    for candle in candles:
        if candle.timestamp.tzinfo is None or candle.timestamp.utcoffset() != timedelta(0):
            raise DataValidationError("Candle timestamps must be UTC.")
        if not all(
            value == value and value not in (float("inf"), float("-inf"))
            for value in (candle.open, candle.high, candle.low, candle.close, candle.volume)
        ):
            raise DataValidationError("Candle OHLCV contains non-finite values.")
        if candle.high < max(candle.open, candle.close) or candle.low > min(
            candle.open, candle.close
        ):
            raise DataValidationError("Candle OHLC values are inconsistent.")
        if candle.high <= candle.low or candle.volume < 0:
            raise DataValidationError("Candle range or volume is invalid.")
        if previous is not None and candle.timestamp != previous + interval:
            raise DataValidationError("Candles are missing, duplicated, or incorrectly ordered.")
        previous = candle.timestamp
        if candle.timestamp + interval > reference:
            raise DataValidationError("Forming candles must not be used.")

    last_close = candles[-1].timestamp + interval
    if reference - last_close > interval * max_stale_intervals:
        raise DataValidationError(f"Stale {timeframe} market data.")
    return candles
