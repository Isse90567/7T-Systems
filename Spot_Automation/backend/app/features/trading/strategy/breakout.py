from datetime import timedelta

from app.features.trading.strategy.types import Candle

BREAKOUT_WINDOW = 6


def next_breakout(
    candles_5m: list[Candle], reversal_candle: Candle, reversal_high: float
) -> Candle | None:
    start = reversal_candle.timestamp + timedelta(minutes=15)
    window = [
        candle
        for candle in candles_5m
        if start <= candle.timestamp < start + timedelta(minutes=BREAKOUT_WINDOW * 5)
    ]
    for candle in window[:BREAKOUT_WINDOW]:
        if candle.close > reversal_high:
            return candle
    return None
