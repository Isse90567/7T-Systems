from datetime import UTC, datetime, timedelta

from app.features.market_data.types import MarketCandle
from app.features.trading.strategy.errors import DataValidationError

INTERVAL_MINUTES = {"5m": 5, "15m": 15, "1h": 60, "4h": 240}
READY_STATUSES = {"READY"}


def validate_market_candles(
    candles: list[MarketCandle],
    timeframe: str,
    now: datetime | None = None,
    stale_intervals: int = 3,
) -> tuple[list[MarketCandle], list[str]]:
    if timeframe not in INTERVAL_MINUTES:
        raise DataValidationError(f"Unsupported timeframe: {timeframe}")
    reference = now or datetime.now(UTC)
    if reference.tzinfo is None:
        raise DataValidationError("Reference time must use UTC.")

    interval = timedelta(minutes=INTERVAL_MINUTES[timeframe])
    accepted: list[MarketCandle] = []
    rejected: list[str] = []
    previous: datetime | None = None
    seen: set[datetime] = set()

    for candle in candles:
        reasons: list[str] = []
        if candle.timeframe != timeframe:
            reasons.append("timeframe mismatch")
        if candle.open_time.tzinfo is None or candle.open_time.utcoffset() != timedelta(0):
            reasons.append("open_time is not UTC")
        if candle.close_time != candle.open_time + interval:
            reasons.append("close_time does not match timeframe")
        if candle.open_time + interval > reference:
            reasons.append("forming candle")
        if candle.open_time.second or candle.open_time.microsecond:
            reasons.append("open_time is not on timeframe boundary")
        if candle.open_time.minute % INTERVAL_MINUTES[timeframe] != 0:
            reasons.append("open_time is not on timeframe boundary")
        values = (candle.open, candle.high, candle.low, candle.close, candle.volume)
        if not all(
            value == value and value not in (float("inf"), float("-inf")) for value in values
        ):
            reasons.append("non-finite OHLCV value")
        if min(candle.open, candle.high, candle.low, candle.close) <= 0:
            reasons.append("non-positive price")
        if candle.volume < 0:
            reasons.append("negative volume")
        if candle.high < max(candle.open, candle.close, candle.low):
            reasons.append("invalid high")
        if candle.low > min(candle.open, candle.close, candle.high):
            reasons.append("invalid low")
        if candle.open_time in seen:
            reasons.append("duplicate open_time")
        if previous is not None and candle.open_time < previous:
            reasons.append("out-of-order candle")
        elif previous is not None and candle.open_time > previous + interval:
            reasons.append("missing candle")

        if reasons:
            detail = "; ".join(reasons)
            rejected.append(f"{candle.open_time.isoformat()}: {detail}")
            if reasons != ["missing candle"]:
                continue
        accepted.append(candle)
        seen.add(candle.open_time)
        previous = candle.open_time

    if not accepted:
        return accepted, rejected
    latest_close = accepted[-1].close_time
    if reference - latest_close > interval * stale_intervals:
        rejected.append(f"latest {timeframe} candle is stale")
        return [], rejected
    return accepted, rejected
