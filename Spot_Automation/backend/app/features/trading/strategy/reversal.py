from app.features.trading.strategy.types import Candle, SupportZone

EPSILON = 1e-12


def rsi_recovery(values: list[float | None], window: int = 12) -> bool:
    series = values[-window:]
    if len(series) < window or any(value is None for value in series):
        return False
    numbers = [float(value) for value in series if value is not None]
    current = numbers[-1]
    if current < 30 or current > 50 or current <= numbers[-2]:
        return False

    touched = False
    crossed = False
    for index, value in enumerate(numbers):
        if value <= 30:
            touched = True
        if touched and index > 0 and numbers[index - 1] <= 30 < value:
            crossed = True
    return touched and crossed


def support_proximity(candle: Candle, zone: SupportZone) -> bool:
    if candle.close < zone.low - EPSILON:
        return False
    return candle.low <= zone.high * 1.001 + EPSILON


def is_hammer(candle: Candle) -> bool:
    body = abs(candle.close - candle.open)
    lower_wick = min(candle.open, candle.close) - candle.low
    upper_wick = candle.high - max(candle.open, candle.close)
    candle_range = candle.high - candle.low
    if candle_range <= 0:
        return False
    return (
        lower_wick >= 2 * body - EPSILON
        and upper_wick <= body + EPSILON
        and body <= 0.35 * candle_range + EPSILON
        and candle.close >= candle.low + 0.60 * candle_range - EPSILON
    )


def is_bullish_engulfing(previous: Candle, current: Candle) -> bool:
    return (
        previous.close < previous.open
        and current.close > current.open
        and current.open <= previous.close + EPSILON
        and current.close >= previous.open - EPSILON
        and current.close > previous.open + EPSILON
    )


def is_reversal(candles: list[Candle], index: int, zone: SupportZone) -> bool:
    if index <= 0 or not support_proximity(candles[index], zone):
        return False
    return is_hammer(candles[index]) or is_bullish_engulfing(candles[index - 1], candles[index])
