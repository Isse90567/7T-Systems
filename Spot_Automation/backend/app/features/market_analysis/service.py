from datetime import timedelta
from typing import Any

from app.core.config import Settings, parse_weights
from app.features.market_data.providers import to_strategy_candle
from app.features.trading.strategy.breakout import next_breakout
from app.features.trading.strategy.decision import REVERSAL_LOOKBACK
from app.features.trading.strategy.indicators import ema, rsi
from app.features.trading.strategy.reversal import (
    is_bullish_engulfing,
    is_hammer,
    is_reversal,
    rsi_recovery,
)
from app.features.trading.strategy.support import (
    count_support_reactions,
    departure_distance,
    find_support_zone,
    median_range_20,
    spread_pct,
)
from app.features.trading.strategy.swings import swing_highs, swing_lows
from app.features.trading.strategy.types import Candle, SupportZone, SwingPoint

ANALYSIS_VERSION = "market-analysis-v1"


def _points_payload(points: list[SwingPoint]) -> list[dict[str, Any]]:
    return [
        {
            "index": point.index,
            "timestamp": point.timestamp.isoformat(),
            "price": point.price,
        }
        for point in points
    ]


def classify_structure(
    highs: list[SwingPoint], lows: list[SwingPoint]
) -> tuple[dict[str, Any], bool]:
    payload: dict[str, Any] = {
        "higher_high": False,
        "lower_high": False,
        "higher_low": False,
        "lower_low": False,
        "classification": "UNDEFINED",
    }
    if len(highs) < 2 or len(lows) < 2:
        return payload, False
    payload["higher_high"] = highs[-1].price > highs[-2].price
    payload["lower_high"] = highs[-1].price < highs[-2].price
    payload["higher_low"] = lows[-1].price > lows[-2].price
    payload["lower_low"] = lows[-1].price < lows[-2].price
    if payload["higher_high"] and payload["higher_low"]:
        payload["classification"] = "BULLISH"
    elif payload["lower_high"] and payload["lower_low"]:
        payload["classification"] = "BEARISH"
    return payload, payload["classification"] == "BULLISH"


def cluster_zones(
    points: list[SwingPoint], tolerance_pct: float, kind: str
) -> list[dict[str, Any]]:
    ordered = sorted(points, key=lambda point: point.price)
    groups: list[list[SwingPoint]] = []
    current: list[SwingPoint] = []
    for point in ordered:
        if current and spread_pct([item.price for item in current] + [point.price]) > tolerance_pct:
            groups.append(current)
            current = []
        current.append(point)
    if current:
        groups.append(current)
    zones: list[dict[str, Any]] = []
    for group in groups:
        if len(group) < 2:
            continue
        zones.append(
            {
                "kind": kind,
                "low": min(point.price for point in group),
                "high": max(point.price for point in group),
                "reaction_count": len(group),
                "timestamps": [point.timestamp.isoformat() for point in group],
            }
        )
    return zones


def _score(
    ema_9: float | None,
    ema_21: float | None,
    rsi_14: float | None,
    structure: dict[str, Any],
    support_zones: list[dict[str, Any]],
    resistance_zones: list[dict[str, Any]],
    patterns: list[dict[str, Any]],
    weights: dict[str, float],
) -> dict[str, Any]:
    evidence = {
        "ema": ema_9 is not None and ema_21 is not None and ema_9 > ema_21,
        "rsi": rsi_14 is not None and rsi_14 >= 50,
        "structure": structure["classification"] == "BULLISH",
        "support": bool(support_zones),
        "resistance": bool(resistance_zones),
        "pattern": bool(patterns),
    }
    total = sum(weights.values())
    achieved = sum(weights[key] for key, value in evidence.items() if value and key in weights)
    score = round(achieved / total * 100, 2) if total > 0 else 0.0
    return {"score": score, "evidence": evidence, "weights": weights}


def _pattern(
    candles: list[Candle], index: int, zone: SupportZone, symbol: str, timeframe: str
) -> str | None:
    candle = candles[index]
    if candle.low > zone.high:
        return None
    if is_hammer(candle):
        return "HAMMER"
    if index > 0 and is_bullish_engulfing(candles[index - 1], candle):
        return "BULLISH_ENGULFING"
    return None


def analyze_snapshot(snapshot: dict[str, Any], settings: Settings) -> dict[str, Any]:
    candles: dict[str, list[Candle]] = {
        timeframe: [to_strategy_candle(candle) for candle in rows]
        for timeframe, rows in snapshot["candles"].items()
    }
    tolerance = settings.market_data_zone_tolerance_pct
    weights = parse_weights(settings.market_analysis_score_weights)
    analysis: dict[str, dict[str, Any]] = {}

    support_zones: list[dict[str, Any]] = []
    resistance_zones: list[dict[str, Any]] = []
    if "1h" in candles:
        swing_lows_1h = swing_lows(candles["1h"])
        swing_highs_1h = swing_highs(candles["1h"])
        support_zones = cluster_zones(swing_lows_1h, tolerance, "SUPPORT")
        resistance_zones = cluster_zones(swing_highs_1h, tolerance, "RESISTANCE")

    reversal_index: int | None = None
    reversal_candle: Candle | None = None
    breakout_candle: Candle | None = None
    zone = (
        find_support_zone(swing_lows(candles["1h"]), tolerance) if "1h" in candles else None
    )
    if zone is not None and "15m" in candles and "5m" in candles:
        start = max(0, len(candles["15m"]) - REVERSAL_LOOKBACK - 1)
        candidates = [
            index
            for index in range(len(candles["15m"]) - 1, start, -1)
            if is_reversal(candles["15m"], index, zone)
        ]
        for index in candidates:
            reversal = candles["15m"][index]
            found = next_breakout(candles["5m"], reversal, reversal.high)
            if found is not None:
                reversal_index, reversal_candle, breakout_candle = index, reversal, found
                break

    for timeframe, items in candles.items():
        closes = [candle.close for candle in items]
        ema_series = ema(closes, 9)
        ema_21_series = ema(closes, 21)
        rsi_series = rsi(closes, 14)
        ema_9 = ema_series[-1] if ema_series else None
        ema_21 = ema_21_series[-1] if ema_21_series else None
        rsi_14 = rsi_series[-1] if rsi_series else None
        highs = swing_highs(items)
        lows = swing_lows(items)
        structure, bullish = classify_structure(highs, lows)
        patterns: list[dict[str, Any]] = []
        summary: dict[str, Any] = {
            "symbol": snapshot["symbol"],
            "pair": snapshot["symbol"],
            "timeframe": timeframe,
            "analysis_version": ANALYSIS_VERSION,
            "data_quality_status": snapshot["data_status"].get(timeframe, "UNKNOWN"),
            "candle_range": snapshot["candle_details"].get(timeframe, {}),
            "latest_analyzed_candle_timestamp": items[-1].timestamp.isoformat() if items else None,
            "ema_9": ema_9,
            "ema_21": ema_21,
            "rsi_14": rsi_14,
            "ema_relationship": (
                "ABOVE" if ema_9 is not None and ema_21 is not None and ema_9 > ema_21
                else "BELOW" if ema_9 is not None and ema_21 is not None and ema_9 < ema_21
                else "EQUAL"
            ),
            "rsi_direction": (
                "UP" if len(rsi_series) > 1 and rsi_14 is not None and rsi_series[-2] is not None
                and rsi_14 > rsi_series[-2]
                else "DOWN" if len(rsi_series) > 1 and rsi_14 is not None
                and rsi_series[-2] is not None and rsi_14 < rsi_series[-2]
                else "FLAT"
            ),
            "confirmed_swing_highs": _points_payload(highs),
            "confirmed_swing_lows": _points_payload(lows),
            "swing_highs": _points_payload(highs),
            "swing_lows": _points_payload(lows),
            "market_structure": {**structure, "bullish": bullish},
            "trend_classification": (
                "BULLISH" if bullish and ema_9 is not None and ema_21 is not None and ema_9 > ema_21
                else "BEARISH" if structure["classification"] == "BEARISH"
                and ema_9 is not None and ema_21 is not None and ema_9 < ema_21
                else "NEUTRAL"
            ),
            "support_zones": [],
            "resistance_zones": [],
            "patterns": [],
            "analysis_score": {},
            "support_reactions": 0,
            "rsi_recovery": False,
            "reversal_pattern": None,
            "breakout_pattern": None,
            "setup_low": None,
        }
        if timeframe == "1h":
            summary["support_zones"] = support_zones
            summary["resistance_zones"] = resistance_zones
            if zone is not None:
                distance = departure_distance(zone.high, median_range_20(items))
                summary["support_zone"] = {"low": zone.low, "high": zone.high}
                summary["support_reactions"] = count_support_reactions(items, zone, distance)
                summary["rsi_recovery"] = rsi_recovery(rsi_series)
        if timeframe == "15m" and reversal_candle is not None:
            name = (
                _pattern(candles["15m"], reversal_index, zone, snapshot["symbol"], timeframe)
                if zone is not None and reversal_index is not None
                else None
            )
            if name is not None:
                patterns.append(
                    {
                        "name": name,
                        "pair": snapshot["symbol"],
                        "timeframe": timeframe,
                        "timestamp": reversal_candle.timestamp.isoformat(),
                        "confirmation_status": "CONFIRMED_CLOSED",
                    }
                )
            summary["reversal_pattern"] = {
                "index": reversal_index,
                "timestamp": reversal_candle.timestamp.isoformat(),
                "high": reversal_candle.high,
                "low": reversal_candle.low,
                "close": reversal_candle.close,
            }
        if timeframe == "5m" and breakout_candle is not None and reversal_candle is not None:
            patterns.append(
                {
                    "name": "BREAKOUT_CONFIRMATION",
                    "pair": snapshot["symbol"],
                    "timeframe": timeframe,
                    "timestamp": breakout_candle.timestamp.isoformat(),
                    "confirmation_status": "CONFIRMED_CLOSED",
                }
            )
            window = [
                candle
                for candle in items
                if reversal_candle.timestamp + timedelta(minutes=15) <= candle.timestamp
                <= breakout_candle.timestamp
            ]
            summary["breakout_pattern"] = {
                "index": items.index(breakout_candle),
                "timestamp": breakout_candle.timestamp.isoformat(),
                "high": breakout_candle.high,
                "low": breakout_candle.low,
                "close": breakout_candle.close,
            }
            summary["setup_low"] = min(
                [reversal_candle.low] + [candle.low for candle in window]
            )
        if timeframe in ("1h", "4h"):
            summary["rsi_14_previous"] = rsi_series[-2] if len(rsi_series) > 1 else None
        summary["patterns"] = patterns
        summary["analysis_score"] = _score(
            ema_9, ema_21, rsi_14, structure, support_zones, resistance_zones, patterns, weights
        )
        analysis[timeframe] = summary
    return {
        "symbol": snapshot["symbol"],
        "analysis": analysis,
        "data_ready": snapshot["data_ready"],
        "data_status": snapshot["data_status"],
        "analysis_version": ANALYSIS_VERSION,
    }
