from app.features.trading.strategy.types import Candle, SwingPoint

WING_SIZE = 2


def swing_highs(candles: list[Candle], wing: int = WING_SIZE) -> list[SwingPoint]:
    points: list[SwingPoint] = []
    for i in range(wing, len(candles) - wing):
        high = candles[i].high
        neighbours = [c.high for c in candles[i - wing : i]] + [
            c.high for c in candles[i + 1 : i + wing + 1]
        ]
        if all(high > value for value in neighbours):
            points.append(SwingPoint(i, candles[i].timestamp, high))
    return points


def swing_lows(candles: list[Candle], wing: int = WING_SIZE) -> list[SwingPoint]:
    points: list[SwingPoint] = []
    for i in range(wing, len(candles) - wing):
        low = candles[i].low
        neighbours = [c.low for c in candles[i - wing : i]] + [
            c.low for c in candles[i + 1 : i + wing + 1]
        ]
        if all(low < value for value in neighbours):
            points.append(SwingPoint(i, candles[i].timestamp, low))
    return points


def bullish_structure(highs: list[SwingPoint], lows: list[SwingPoint]) -> bool:
    if len(highs) < 2 or len(lows) < 2:
        return False
    return highs[-1].price > highs[-2].price and lows[-1].price > lows[-2].price
