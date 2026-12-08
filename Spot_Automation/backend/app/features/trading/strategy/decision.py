import math
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import NAMESPACE_URL, uuid5

from app.core.config import Settings, get_settings
from app.features.trading.strategy.breakout import BREAKOUT_WINDOW
from app.features.trading.strategy.candles import validate_candles
from app.features.trading.strategy.errors import DataValidationError, RejectedSetup
from app.features.trading.strategy.risk import (
    CostEstimate,
    entry_distance_valid,
    net_risk_reward,
    stop_loss,
    take_profit,
)
from app.features.trading.strategy.types import Candle, SymbolFilters

REVERSAL_LOOKBACK = 12
TIMEFRAME_MINUTES = {"4h": 240, "1h": 60, "15m": 15, "5m": 5}


@dataclass(frozen=True)
class SetupInput:
    symbol: str
    candles_4h: list[Candle]
    candles_1h: list[Candle]
    candles_15m: list[Candle]
    candles_5m: list[Candle]
    ask: float
    filters: SymbolFilters
    costs: CostEstimate | None
    now: datetime | None = None
    run_id: str | None = None
    analysis: dict | None = None
    settings: Settings | None = None


def _number(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _analysis_section(analysis: dict | None, timeframe: str) -> dict[str, Any]:
    section = analysis.get(timeframe) if isinstance(analysis, dict) else None
    return section if isinstance(section, dict) else {}


def _analysis_number(section: dict[str, Any], name: str) -> float | None:
    return _number(section.get(name))


def _analysis_bool(section: dict[str, Any], name: str) -> bool | None:
    value = section.get(name)
    return value if isinstance(value, bool) else None


def _zone(section: dict[str, Any], name: str) -> dict[str, Any] | None:
    value = section.get(name)
    return value if isinstance(value, dict) else None


def _timestamp(value: Any) -> datetime | None:
    if isinstance(value, datetime):
        parsed = value
    elif isinstance(value, str):
        try:
            parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return None
    else:
        return None
    if parsed.tzinfo is None:
        return parsed.replace(tzinfo=UTC)
    return parsed.astimezone(UTC)


def _timestamp_text(value: Any) -> str | None:
    if isinstance(value, str) and value:
        return value
    parsed = _timestamp(value)
    return parsed.isoformat() if parsed is not None else None


@dataclass
class TradeDecision:
    symbol: str
    decision: str
    timestamp: datetime
    validation_results: dict[str, bool] = field(default_factory=dict)
    entry_price: float | None = None
    stop_loss: float | None = None
    take_profit: float | None = None
    risk_reward: float | None = None
    signal_id: str | None = None
    rejection_reason: str | None = None
    failed_condition: str | None = None
    outcome: str | None = None
    failed_conditions: list[str] = field(default_factory=list)
    strategy_rule_version: str | None = None
    analysis_version: str | None = None
    candle_timestamps: dict[str, str] = field(default_factory=dict)
    direction: str | None = None
    planned_entry_price: float | None = None
    expected_net_risk_reward: float | None = None

    def as_dict(self) -> dict:
        return {
            "symbol": self.symbol,
            "decision": self.decision,
            "outcome": self.outcome or self.decision,
            "decision_timestamp": self.timestamp.isoformat(),
            "strategy_validation_results": dict(self.validation_results),
            "failed_conditions": list(self.failed_conditions),
            "rejection_reason": self.rejection_reason,
            "failed_condition": self.failed_condition,
            "signal_id": self.signal_id,
            "strategy_rule_version": self.strategy_rule_version,
            "analysis_version": self.analysis_version,
            "candle_timestamps": dict(self.candle_timestamps),
            "direction": self.direction,
            "planned_entry_price": self.planned_entry_price,
            "stop_loss": self.stop_loss,
            "take_profit": self.take_profit,
            "expected_net_risk_reward": self.expected_net_risk_reward,
            "entry_price": self.entry_price,
            "risk_reward": self.risk_reward,
            "validation_results": dict(self.validation_results),
        }


def _signal_id(symbol: str, seed: str) -> str:
    return str(uuid5(NAMESPACE_URL, f"{symbol}:{seed}"))


def evaluate_setup(data: SetupInput) -> TradeDecision:
    settings = data.settings or get_settings()
    now = data.now or datetime.now(UTC)
    results: dict[str, bool] = {}
    failed_conditions: list[str] = []
    candle_timestamps: dict[str, str] = {}
    analysis_version: str | None = None
    decision = TradeDecision(
        symbol=data.symbol,
        decision="NOT_QUALIFIED",
        timestamp=now,
        signal_id=_signal_id(data.symbol, data.run_id or now.isoformat()),
    )

    def finish() -> TradeDecision:
        decision.outcome = decision.decision
        decision.validation_results = results
        decision.failed_conditions = failed_conditions
        decision.strategy_rule_version = settings.strategy_rule_version
        decision.analysis_version = analysis_version
        decision.candle_timestamps = candle_timestamps
        return decision

    def reject(reason: str, condition: str) -> None:
        decision.rejection_reason = reason
        decision.failed_condition = condition
        results[condition] = False
        if condition not in failed_conditions:
            failed_conditions.append(condition)
        raise RejectedSetup(reason, condition)

    def check(name: str, passed: bool, reason: str, condition: str) -> None:
        results[name] = bool(passed)
        if not passed:
            reject(reason, condition)

    candles = {
        "4h": data.candles_4h,
        "1h": data.candles_1h,
        "15m": data.candles_15m,
        "5m": data.candles_5m,
    }
    try:
        for timeframe, rows in candles.items():
            validate_candles(
                rows,
                timeframe,
                now,
                settings.market_data_freshness_stale_intervals,
            )
            if rows:
                candle_timestamps[timeframe] = rows[-1].timestamp.isoformat()
        results["market_data_valid"] = True
    except DataValidationError as exc:
        condition = str(exc)
        results["market_data_valid"] = False
        results[condition] = False
        decision.rejection_reason = "Market data validation failed."
        decision.failed_condition = condition
        failed_conditions.append(condition)
        return finish()

    try:
        sections = {
            timeframe: _analysis_section(data.analysis, timeframe) for timeframe in candles
        }
        check(
            "stage2_analysis_available",
            isinstance(data.analysis, dict) and all(sections.values()),
            "Stage 2 analysis is unavailable.",
            "STAGE2_ANALYSIS_REQUIRED",
        )
        for section in sections.values():
            version = section.get("analysis_version")
            if isinstance(version, str) and version:
                analysis_version = version
        for timeframe, section in sections.items():
            text = _timestamp_text(section.get("latest_analyzed_candle_timestamp"))
            if text is not None:
                candle_timestamps[timeframe] = text

        a4, a1, a15, a5 = sections["4h"], sections["1h"], sections["15m"], sections["5m"]

        ema9_4 = _analysis_number(a4, "ema_9")
        ema21_4 = _analysis_number(a4, "ema_21")
        rsi4 = _analysis_number(a4, "rsi_14")
        check(
            "trend_4h",
            ema9_4 is not None and ema21_4 is not None and ema9_4 > ema21_4,
            "4H bullish trend is not confirmed.",
            "4H_EMA_9_GT_EMA_21",
        )
        check(
            "rsi_4h",
            rsi4 is not None and rsi4 > 50,
            "4H bullish trend is not confirmed.",
            "4H_RSI_14_GT_50",
        )
        structure = _zone(a4, "market_structure") or {}
        higher_high = _analysis_bool(structure, "higher_high")
        higher_low = _analysis_bool(structure, "higher_low")
        structure_ok = (
            bool(higher_high and higher_low)
            if higher_high is not None and higher_low is not None
            else _analysis_bool(structure, "bullish") is True
        )
        check(
            "structure_4h",
            structure_ok,
            "Required confirmed swing points are unavailable.",
            "4H_HIGHER_HIGHS_AND_HIGHER_LOWS",
        )

        support_zone = _zone(a1, "support_zone") or {}
        zone_low = _analysis_number(support_zone, "low")
        zone_high = _analysis_number(support_zone, "high")
        check(
            "support_zone_1h",
            zone_low is not None and zone_high is not None and 0 < zone_low <= zone_high,
            "1H support zone is invalid.",
            "1H_SWING_LOW_CLUSTER",
        )
        reactions = _analysis_number(a1, "support_reactions")
        check(
            "support_reactions_1h",
            reactions is not None and reactions >= 2,
            "Fewer than two separate support reactions exist.",
            "1H_TWO_SEPARATE_REACTIONS",
        )
        check(
            "rsi_recovery_1h",
            _analysis_bool(a1, "rsi_recovery") is True,
            "1H RSI recovery condition fails.",
            "1H_RSI_RECOVERY",
        )
        ema9_1 = _analysis_number(a1, "ema_9")
        ema21_1 = _analysis_number(a1, "ema_21")
        rsi1 = _analysis_number(a1, "rsi_14")
        rsi1_previous = _analysis_number(a1, "rsi_14_previous")
        clearly_below = bool(
            ema9_1 is not None
            and ema21_1 is not None
            and ema21_1 > 0
            and ema9_1 <= ema21_1 * (1 - settings.bearish_ema_gap_pct / 100)
        )
        rsi_drop = bool(
            rsi1 is not None
            and rsi1_previous is not None
            and rsi1_previous - rsi1 >= settings.bearish_rsi_drop_points
        )
        results["ema_1h"] = not clearly_below
        results["rsi_momentum_1h"] = not rsi_drop
        if clearly_below or rsi_drop:
            reject(
                "1H bearish momentum filter rejected the setup.",
                "1H_BEARISH_EMA_GAP" if clearly_below else "1H_BEARISH_RSI_DROP",
            )
        results["bearish_filter_1h"] = True

        reversal = _zone(a15, "reversal_pattern")
        check(
            "reversal_15m",
            reversal is not None,
            "No valid 15M bullish reversal exists.",
            "15M_HAMMER_OR_BULLISH_ENGULFING",
        )
        assert reversal is not None
        reversal_ts = _timestamp(reversal.get("timestamp"))
        reversal_high = _number(reversal.get("high"))
        reversal_low = _number(reversal.get("low"))
        check(
            "reversal_15m",
            reversal_ts is not None and reversal_high is not None and reversal_low is not None,
            "No valid 15M bullish reversal exists.",
            "15M_HAMMER_OR_BULLISH_ENGULFING",
        )
        assert reversal_ts is not None and reversal_high is not None and reversal_low is not None
        decision.signal_id = _signal_id(data.symbol, reversal_ts.isoformat())
        reversal_text = _timestamp_text(reversal.get("timestamp"))
        if reversal_text is not None:
            candle_timestamps["reversal"] = reversal_text

        raw_patterns = a15.get("patterns")
        patterns = raw_patterns if isinstance(raw_patterns, list) else []
        pattern_names = {
            str(item.get("name")).upper()
            for item in patterns
            if isinstance(item, dict)
            and isinstance(item.get("name"), str)
            and (item.get("timestamp") is None or _timestamp(item.get("timestamp")) == reversal_ts)
        }
        if not pattern_names:
            pattern_names.update(
                str(reversal[name]).upper()
                for name in ("name", "pattern")
                if isinstance(reversal.get(name), str)
            )
        check(
            "pattern_15m",
            bool(pattern_names & {"HAMMER", "BULLISH_ENGULFING"}),
            "No valid 15M bullish reversal exists.",
            "15M_HAMMER_OR_BULLISH_ENGULFING",
        )
        unconfirmed = any(
            isinstance(item, dict)
            and item.get("name") in ("HAMMER", "BULLISH_ENGULFING")
            and isinstance(item.get("confirmation_status"), str)
            and item["confirmation_status"] != "CONFIRMED_CLOSED"
            for item in patterns
        )
        check(
            "reversal_confirmed_15m",
            not unconfirmed,
            "15M reversal candle is not confirmed closed.",
            "15M_REVERSAL_UNCONFIRMED",
        )

        breakout = _zone(a5, "breakout_pattern")
        check(
            "breakout_5m",
            breakout is not None,
            "5M breakout is not confirmed within six candles.",
            "5M_CLOSE_ABOVE_REVERSAL_HIGH",
        )
        assert breakout is not None
        breakout_ts = _timestamp(breakout.get("timestamp"))
        breakout_close = _number(breakout.get("close"))
        breakout_high = _number(breakout.get("high"))
        check(
            "breakout_5m",
            breakout_ts is not None
            and breakout_close is not None
            and breakout_close > reversal_high,
            "5M breakout is not confirmed within six candles.",
            "5M_CLOSE_ABOVE_REVERSAL_HIGH",
        )
        assert breakout_ts is not None and breakout_close is not None
        if breakout_high is None:
            breakout_high = reversal_high
        breakout_text = _timestamp_text(breakout.get("timestamp"))
        if breakout_text is not None:
            candle_timestamps["breakout"] = breakout_text
        reversal_close = reversal_ts + timedelta(minutes=TIMEFRAME_MINUTES["15m"])
        window_end = reversal_close + timedelta(minutes=BREAKOUT_WINDOW * TIMEFRAME_MINUTES["5m"])
        check(
            "breakout_link_5m",
            reversal_close <= breakout_ts < window_end,
            "5M breakout is not linked to the 15M reversal.",
            "5M_BREAKOUT_LINK_INVALID",
        )

        latest = _timestamp(a5.get("latest_analyzed_candle_timestamp"))
        latest_ts = latest if latest is not None else data.candles_5m[-1].timestamp
        closed_candles = math.floor(
            (latest_ts - breakout_ts).total_seconds() / (TIMEFRAME_MINUTES["5m"] * 60) + 1e-9
        )
        check(
            "confirmation_freshness_5m",
            0 <= closed_candles <= settings.confirmation_expiry_candles,
            "5M breakout confirmation has expired.",
            "5M_CONFIRMATION_EXPIRED",
        )

        entry = data.ask
        check(
            "entry_price_valid",
            math.isfinite(entry) and entry > 0,
            "Entry price is invalid.",
            "INVALID_ENTRY_PRICE",
        )
        check(
            "entry_distance",
            entry_distance_valid(entry, breakout_high, settings.max_entry_deviation_pct),
            "Entry price exceeds the permitted distance.",
            "ENTRY_DEVIATION_EXCEEDED",
        )

        setup_low = _analysis_number(a5, "setup_low")
        if setup_low is None or setup_low <= 0:
            setup_low = reversal_low
        try:
            stop = stop_loss(setup_low, entry, data.filters, settings.stop_loss_buffer_pct)
        except RejectedSetup as exc:
            results["stop_loss_valid"] = False
            reject(exc.failed_condition, exc.reason)
        zones = a1.get("resistance_zones")
        if not isinstance(zones, list) or not zones:
            zones = a1.get("swing_highs")
        try:
            target = take_profit(zones if isinstance(zones, list) else [], entry)
        except RejectedSetup as exc:
            results["take_profit_valid"] = False
            reject(exc.failed_condition, exc.reason)
        try:
            rr = net_risk_reward(entry, stop, target, data.costs)
        except RejectedSetup as exc:
            results["risk_reward"] = False
            reject(exc.failed_condition, exc.reason)
        check(
            "risk_reward",
            rr >= settings.min_risk_reward,
            f"Net Risk/Reward is below {settings.min_risk_reward}:1.",
            "NET_RR_BELOW_MIN",
        )
        results["stop_loss_valid"] = True
        results["take_profit_valid"] = True

        decision.decision = "QUALIFIED"
        decision.direction = "LONG"
        decision.entry_price = entry
        decision.planned_entry_price = entry
        decision.stop_loss = stop
        decision.take_profit = target
        decision.risk_reward = rr
        decision.expected_net_risk_reward = rr
        return finish()
    except RejectedSetup:
        return finish()
