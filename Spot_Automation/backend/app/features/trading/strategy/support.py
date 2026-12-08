from statistics import median

from app.features.trading.strategy.types import Candle, ResistanceZone, SupportZone, SwingPoint

MAX_CLUSTER_SPREAD_PCT = 0.25


def spread_pct(prices: list[float]) -> float:
    average = sum(prices) / len(prices)
    if average <= 0:
        return float("inf")
    return (max(prices) - min(prices)) / average * 100


def find_support_zone(
    lows: list[SwingPoint], max_spread_pct: float = MAX_CLUSTER_SPREAD_PCT
) -> SupportZone | None:
    best: SupportZone | None = None
    best_end = -1
    for end in range(len(lows) - 1, 0, -1):
        for start in range(end - 1, -1, -1):
            group = lows[start : end + 1]
            prices = [point.price for point in group]
            if spread_pct(prices) <= max_spread_pct:
                if end > best_end or (
                    end == best_end and best and len(group) > len(best.swing_lows)
                ):
                    best = SupportZone(min(prices), max(prices), tuple(group))
                    best_end = end
    return best


def median_range_20(candles: list[Candle]) -> float:
    window = candles[-21:-1] if len(candles) >= 21 else candles[:-1]
    if not window:
        return 0.0
    return median([candle.high - candle.low for candle in window])


def departure_distance(zone_high: float, median_range: float) -> float:
    return max(0.005 * zone_high, median_range)


def count_support_reactions(candles: list[Candle], zone: SupportZone, distance: float) -> int:
    reactions = 0
    touched = False
    departed = False
    for candle in candles:
        reaches = candle.low <= zone.high and candle.high >= zone.low
        if departed and reaches:
            reactions += 1
            departed = False
            touched = True
            continue
        if reaches:
            touched = True
        if touched and candle.close >= zone.high + distance:
            departed = True
            touched = False
    return reactions


def nearest_resistance(
    highs: list[SwingPoint], entry: float, max_spread_pct: float = MAX_CLUSTER_SPREAD_PCT
) -> ResistanceZone | None:
    candidates = sorted((point for point in highs if point.price > entry), key=lambda p: p.price)
    if not candidates:
        return None

    clusters: list[list[SwingPoint]] = []
    current = [candidates[0]]
    for point in candidates[1:]:
        if spread_pct([item.price for item in current] + [point.price]) <= max_spread_pct:
            current.append(point)
        else:
            clusters.append(current)
            current = [point]
    clusters.append(current)

    zones = [
        ResistanceZone(min(p.price for p in group), max(p.price for p in group), tuple(group))
        for group in clusters
    ]
    return min(zones, key=lambda zone: zone.low)
