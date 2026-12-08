import math
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from typing import Any
from uuid import NAMESPACE_URL, uuid5

from app.core.config import Settings, parse_weights
from app.features.trading.strategy.errors import RejectedSetup
from app.features.trading.strategy.risk import (
    CostEstimate,
    net_risk_reward,
    position_quantity,
    round_down_to_tick,
)
from app.features.trading.strategy.types import SymbolFilters

ACTIVE_POSITION_STATUSES = {
    "OPEN",
    "PARTIALLY_CLOSED",
    "CLOSING",
    "RECONCILIATION_REQUIRED",
}
ACTIVE_ORDER_STATUSES = {"NEW", "PARTIALLY_FILLED", "PENDING_NEW", "ACKNOWLEDGED"}
RANK_FIELDS = ("quality", "risk_reward", "entry_distance", "freshness", "support")
EPSILON = 1e-9


@dataclass
class AccountState:
    equity_usdt: float
    available_usdt: float
    positions: list[dict[str, Any]]
    pending_orders: list[dict[str, Any]]
    prices: dict[str, float]
    filters: dict[str, SymbolFilters]
    costs: CostEstimate


def build_final_decisions(
    qualifications: list[dict],
    account: AccountState,
    settings: Settings,
    now: datetime | None = None,
) -> list[dict]:
    moment = _moment(now)
    ranked = _rank_qualifications(qualifications, account, settings, moment)
    open_symbols, pending_symbols, position_count, pending_count, existing_risk = _account_exposure(
        qualifications, account
    )
    exposure_symbols = open_symbols | pending_symbols
    equity = _number(account.equity_usdt)
    available = _number(account.available_usdt)
    max_risk = (equity or 0.0) * settings.max_open_risk_pct / 100
    per_trade_risk = (equity or 0.0) * settings.risk_per_trade_pct / 100
    remaining_risk = max_risk - existing_risk
    remaining_available = available or 0.0
    seen_symbols: set[str] = set()
    seen_signals: set[str] = set()
    approved_symbols: set[str] = set()
    decisions: list[dict[str, Any]] = []

    for index, qualification in enumerate(qualifications):
        rank_info = ranked.get(index)
        decision = _base_decision(qualification, account, settings, moment, rank_info)
        if rank_info is not None:
            decision["rank"] = rank_info[0]
        symbol = str(decision["symbol"])

        if str(qualification.get("decision")) != "QUALIFIED":
            conditions = list(qualification.get("failed_conditions") or [])
            stage_condition = qualification.get("failed_condition")
            if isinstance(stage_condition, str) and stage_condition:
                conditions.append(stage_condition)
            if "NOT_QUALIFIED" not in conditions:
                conditions.append("NOT_QUALIFIED")
            decision["failed_conditions"] = conditions
            decision["failed_condition"] = "NOT_QUALIFIED"
            decision["rejection_reason"] = (
                qualification.get("rejection_reason") or "Stage 3 did not qualify the setup."
            )
            decisions.append(decision)
            continue

        if symbol in seen_symbols:
            decisions.append(_reject(decision, "DUPLICATE_SYMBOL", f"{symbol} is duplicated."))
            continue
        seen_symbols.add(symbol)
        signal = qualification.get("signal_id")
        if isinstance(signal, str) and signal:
            if signal in seen_signals:
                decisions.append(
                    _reject(decision, "DUPLICATE_STRATEGY_SIGNAL", "Strategy signal is duplicated.")
                )
                continue
            seen_signals.add(signal)

        if equity is None or equity <= 0:
            decisions.append(
                _reject(decision, "INVALID_ACCOUNT_STATE", "Account equity is invalid.")
            )
            continue
        if available is None or available <= 0:
            decisions.append(
                _reject(decision, "INSUFFICIENT_BALANCE", "Available USDT balance is insufficient.")
            )
            continue

        entry = _number(account.prices.get(symbol))
        if entry is None or entry <= 0:
            decision["entry_price"] = None
            decisions.append(
                _reject(
                    decision,
                    "EXECUTABLE_PRICE_UNAVAILABLE",
                    "Executable price is unavailable.",
                )
            )
            continue
        decision["entry_price"] = entry

        planned = decision["planned_entry_price"]
        if not isinstance(planned, float) or planned <= 0:
            decisions.append(
                _reject(decision, "INVALID_PLANNED_ENTRY_PRICE", "Planned entry price is invalid.")
            )
            continue

        filters = account.filters.get(symbol)
        if filters is None:
            decisions.append(
                _reject(decision, "SYMBOL_FILTERS_MISSING", "Exchange filters are unavailable.")
            )
            continue
        status = getattr(filters, "status", None)
        spot_trading = getattr(filters, "is_spot_trading", None)
        if (status is not None and str(status).upper() != "TRADING") or spot_trading is False:
            decisions.append(_reject(decision, "SYMBOL_NOT_TRADABLE", "Symbol is not tradable."))
            continue
        steps = _filter_steps(filters)
        if steps is None:
            decisions.append(
                _reject(decision, "INVALID_SYMBOL_FILTERS", "Exchange filters are invalid.")
            )
            continue
        tick_size, step_size = steps
        min_price = _number(getattr(filters, "min_price", 0.0)) or 0.0
        min_notional = _number(getattr(filters, "min_notional", 0.0)) or 0.0

        stop = decision["stop_loss"]
        target = decision["take_profit"]
        if (
            not isinstance(stop, float)
            or stop <= 0
            or stop >= entry
            or (min_price > 0 and stop < min_price)
        ):
            decisions.append(_reject(decision, "INVALID_STOP_LOSS", "Stop Loss is invalid."))
            continue
        if not isinstance(target, float) or target <= entry:
            decisions.append(_reject(decision, "INVALID_TAKE_PROFIT", "Take Profit is invalid."))
            continue

        deviation = abs(entry - planned) / planned * 100
        if deviation > settings.max_entry_deviation_pct + EPSILON:
            decisions.append(
                _reject(decision, "ENTRY_DEVIATION_EXCEEDED", "Executable price deviates too far.")
            )
            continue

        try:
            fresh_rr = net_risk_reward(entry, stop, target, account.costs)
        except (RejectedSetup, ZeroDivisionError):
            decisions.append(_reject(decision, "INVALID_RISK_REWARD", "Risk/Reward is invalid."))
            continue
        decision["net_risk_reward"] = fresh_rr
        decision["risk_reward"] = fresh_rr
        if fresh_rr < settings.min_risk_reward:
            decisions.append(
                _reject(decision, "NET_RR_BELOW_MIN", "Net Risk/Reward is below the minimum.")
            )
            continue

        if symbol in exposure_symbols:
            decisions.append(
                _reject(decision, "SAME_PAIR_EXPOSURE", f"{symbol} already has market exposure.")
            )
            continue
        if (
            position_count + pending_count + len(approved_symbols)
            >= settings.max_open_positions
        ):
            decisions.append(
                _reject(decision, "MAX_OPEN_POSITIONS_EXCEEDED", "Position limit reached.")
            )
            continue

        try:
            quantity = position_quantity(
                equity,
                entry,
                stop,
                account.costs,
                filters,
                max_risk_pct=settings.risk_per_trade_pct / 100,
                max_notional_pct=1.0,
            )
        except RejectedSetup as exc:
            decisions.append(_reject(decision, "INVALID_QUANTITY", str(exc)))
            continue
        if quantity <= 0:
            decisions.append(_reject(decision, "INVALID_QUANTITY", "Quantity is invalid."))
            continue

        entry_factor = 1 + account.costs.entry_fee + account.costs.entry_slippage
        if entry_factor <= 0 or remaining_risk <= 0 or remaining_available <= 0:
            condition = (
                "INSUFFICIENT_BALANCE" if remaining_available <= 0 else "MAX_OPEN_RISK_EXCEEDED"
            )
            reason = (
                "Available USDT balance is insufficient."
                if condition == "INSUFFICIENT_BALANCE"
                else "Aggregate risk budget is exhausted."
            )
            decisions.append(_reject(decision, condition, reason))
            continue

        risk_per_unit = max(entry - stop, EPSILON)
        quantity = min(quantity, remaining_risk / risk_per_unit)
        quantity = min(quantity, remaining_available / (entry * entry_factor))
        max_qty = _number(getattr(filters, "max_qty", None))
        if max_qty is not None and max_qty > 0:
            quantity = min(quantity, max_qty)
        max_notional = _number(getattr(filters, "max_notional", None))
        if max_notional is not None and max_notional > 0:
            quantity = min(quantity, max_notional / (entry * entry_factor))
        try:
            quantity = round_down_to_tick(quantity, step_size)
        except RejectedSetup as exc:
            decisions.append(_reject(decision, "INVALID_SYMBOL_FILTERS", str(exc)))
            continue
        if quantity <= 0:
            decisions.append(
                _reject(decision, "INSUFFICIENT_BALANCE", "Available balance cannot fund a lot.")
            )
            continue

        notional = quantity * entry
        capital = quantity * entry * entry_factor
        fees = notional * account.costs.entry_fee
        risk_amount = quantity * (entry - stop)

        if capital > remaining_available + EPSILON:
            decisions.append(
                _reject(decision, "INSUFFICIENT_BALANCE", "Balance cannot cover costs and fees.")
            )
            continue
        if notional + EPSILON < max(settings.min_trade_notional_usdt, min_notional):
            decisions.append(
                _reject(decision, "MIN_NOTIONAL_NOT_MET", "Order notional is below the minimum.")
            )
            continue
        if risk_amount > per_trade_risk + EPSILON:
            decisions.append(
                _reject(
                    decision,
                    "RISK_PER_TRADE_EXCEEDED",
                    "Trade risk exceeds the per-trade limit.",
                )
            )
            continue
        if risk_amount > remaining_risk + EPSILON:
            decisions.append(
                _reject(decision, "MAX_OPEN_RISK_EXCEEDED", "Aggregate risk limit reached.")
            )
            continue

        decision["decision"] = "BUY"
        decision["outcome"] = "BUY"
        decision["approved_quantity"] = quantity
        decision["allocated_capital"] = capital
        decision["risk_amount"] = risk_amount
        decision["estimated_fees"] = fees
        approved_symbols.add(symbol)
        remaining_available -= capital
        remaining_risk -= risk_amount
        decisions.append(decision)

    decisions.sort(
        key=lambda item: (
            item["decision"] != "BUY",
            item["rank"] if isinstance(item["rank"], int) else 10**9,
            str(item["symbol"]),
        )
    )
    return decisions


def _moment(value: datetime | None) -> datetime:
    moment = value or datetime.now(UTC)
    if moment.tzinfo is None:
        return moment.replace(tzinfo=UTC)
    return moment.astimezone(UTC)


def _number(value: Any) -> float | None:
    if value is None or isinstance(value, bool):
        return None
    try:
        number = float(value)
    except (TypeError, ValueError):
        return None
    return number if math.isfinite(number) else None


def _reject(decision: dict[str, Any], condition: str, reason: str) -> dict[str, Any]:
    decision["decision"] = "NO_TRADE"
    decision["outcome"] = "NO_TRADE"
    if condition not in decision["failed_conditions"]:
        decision["failed_conditions"].append(condition)
    if decision["failed_condition"] is None:
        decision["failed_condition"] = condition
    if decision["rejection_reason"] is None:
        decision["rejection_reason"] = reason
    return decision


def _validation_results(qualification: dict[str, Any]) -> dict[str, Any]:
    raw = qualification.get("strategy_validation_results")
    if not isinstance(raw, dict):
        raw = qualification.get("validation_results")
    return dict(raw) if isinstance(raw, dict) else {}


def _unit_score(value: float) -> float:
    if value <= 0:
        return 0.0
    if value <= 1:
        return value
    if value <= 100:
        return value / 100
    return 1.0


def _analysis_score(value: Any, depth: int = 0) -> float | None:
    if depth > 5:
        return None
    if isinstance(value, dict):
        if "analysis_score" in value:
            raw = value["analysis_score"]
            if isinstance(raw, dict):
                for key in ("score", "value"):
                    number = _number(raw.get(key))
                    if number is not None:
                        return _unit_score(number)
            number = _number(raw)
            if number is not None:
                return _unit_score(number)
        for item in value.values():
            if isinstance(item, (dict, list)):
                found = _analysis_score(item, depth + 1)
                if found is not None:
                    return found
    elif isinstance(value, list):
        for item in value:
            if isinstance(item, (dict, list)):
                found = _analysis_score(item, depth + 1)
                if found is not None:
                    return found
    return None


def _quality_evidence(qualification: dict[str, Any], results: dict[str, Any]) -> float:
    inputs = qualification.get("decision_inputs")
    score = _analysis_score(inputs) if isinstance(inputs, (dict, list)) else None
    if score is not None:
        return score
    if not results:
        return 0.0
    return sum(1 for value in results.values() if value is True) / len(results)


def _freshness_evidence(qualification: dict[str, Any], now: datetime, settings: Settings) -> float:
    timestamps = qualification.get("candle_timestamps")
    raw = timestamps.get("breakout") if isinstance(timestamps, dict) else None
    if not isinstance(raw, str):
        return 0.0
    try:
        parsed = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    except ValueError:
        return 0.0
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=UTC)
    age = max(0.0, (now - parsed.astimezone(UTC)).total_seconds() / 300)
    expiry = max(settings.confirmation_expiry_candles, 1)
    return max(0.0, 1 - age / expiry)


def _evidence(
    qualification: dict[str, Any],
    account: AccountState,
    settings: Settings,
    now: datetime,
    results: dict[str, Any],
) -> dict[str, float]:
    symbol = str(qualification.get("symbol") or "")
    planned = _number(qualification.get("planned_entry_price"))
    if planned is None:
        planned = _number(qualification.get("entry_price"))
    executable = _number(account.prices.get(symbol))
    distance = 0.0
    if planned and planned > 0 and executable and executable > 0:
        distance = abs(executable - planned) / planned * 100
    max_deviation = max(settings.max_entry_deviation_pct, EPSILON)
    rr = _number(qualification.get("net_risk_reward"))
    if rr is None:
        rr = _number(qualification.get("expected_net_risk_reward"))
    if rr is None:
        rr = _number(qualification.get("risk_reward"))
    support_keys = [key for key in results if "support" in key.lower()]
    return {
        "quality": _quality_evidence(qualification, results),
        "risk_reward": min(max(rr or 0.0, 0.0), 5.0) / 5.0,
        "entry_distance": max(0.0, 1 - distance / max_deviation),
        "freshness": _freshness_evidence(qualification, now, settings),
        "support": (
            sum(1 for key in support_keys if results[key] is True) / len(support_keys)
            if support_keys
            else 0.0
        ),
    }


def _rank_qualifications(
    qualifications: list[dict[str, Any]],
    account: AccountState,
    settings: Settings,
    now: datetime,
) -> dict[int, tuple[int, dict[str, float], float]]:
    configured = parse_weights(settings.ranking_weights)
    weights = {name: max(_number(configured.get(name)) or 0.0, 0.0) for name in RANK_FIELDS}
    total_weight = sum(weights.values()) or 1.0
    scored: list[tuple[int, str, dict[str, float], float]] = []
    for index, qualification in enumerate(qualifications):
        if str(qualification.get("decision")) != "QUALIFIED":
            continue
        results = _validation_results(qualification)
        evidence = _evidence(qualification, account, settings, now, results)
        score = sum(weights[name] * evidence[name] for name in RANK_FIELDS) / total_weight
        scored.append((index, str(qualification.get("symbol") or ""), evidence, score))
    scored.sort(key=lambda item: (-item[3], item[1], item[0]))
    return {item[0]: (rank, item[2], item[3]) for rank, item in enumerate(scored, start=1)}


def _filter_steps(filters: SymbolFilters) -> tuple[float, float] | None:
    tick = _number(getattr(filters, "tick_size", None))
    step = _number(getattr(filters, "step_size", None))
    if tick is None or step is None or tick <= 0 or step <= 0:
        return None
    return tick, step


def _account_exposure(
    qualifications: list[dict[str, Any]], account: AccountState
) -> tuple[set[str], set[str], int, int, float]:
    plans: dict[str, tuple[float | None, float | None]] = {}
    for qualification in qualifications:
        symbol = str(qualification.get("symbol") or "")
        if symbol not in plans:
            planned = _number(qualification.get("planned_entry_price"))
            if planned is None:
                planned = _number(qualification.get("entry_price"))
            plans[symbol] = (planned, _number(qualification.get("stop_loss")))

    open_symbols: set[str] = set()
    position_count = 0
    position_risks: list[float] = []
    for position in account.positions:
        status = str(
            position.get("position_status") or position.get("status") or "OPEN"
        ).upper()
        if status not in ACTIVE_POSITION_STATUSES:
            continue
        symbol = str(position.get("symbol") or "")
        open_symbols.add(symbol)
        position_count += 1
        amount = _number(position.get("risk_amount"))
        if amount is None:
            quantity = _number(position.get("current_quantity") or position.get("quantity"))
            entry = _number(position.get("entry_price"))
            stop = _number(position.get("stop_loss"))
            if quantity is None or entry is None or stop is None or stop >= entry:
                continue
            amount = quantity * (entry - stop)
        position_risks.append(max(amount, 0.0))

    pending_symbols: set[str] = set()
    pending_count = 0
    pending_risk = 0.0
    for order in account.pending_orders:
        if str(order.get("side", "")).upper() != "BUY":
            continue
        status = str(order.get("status") or "NEW").upper()
        if status not in ACTIVE_ORDER_STATUSES:
            continue
        symbol = str(order.get("symbol") or "")
        pending_symbols.add(symbol)
        pending_count += 1
        quantity = _number(order.get("origQty") or order.get("quantity"))
        price = _number(order.get("price"))
        stop = _number(order.get("stopPrice") or order.get("stopLoss"))
        planned, planned_stop = plans.get(symbol, (None, None))
        if price is None:
            price = planned
        if stop is None:
            stop = planned_stop
        if quantity is None or quantity <= 0 or price is None or price <= 0:
            continue
        if stop is not None and 0 < stop < price:
            pending_risk += quantity * (price - stop)
        else:
            pending_risk += quantity * price

    return (
        open_symbols,
        pending_symbols,
        position_count,
        pending_count,
        sum(position_risks) + pending_risk,
    )


def _base_decision(
    qualification: dict[str, Any],
    account: AccountState,
    settings: Settings,
    now: datetime,
    rank_info: tuple[int, dict[str, float], float] | None,
) -> dict[str, Any]:
    symbol = str(qualification.get("symbol") or "")
    run_id = qualification.get("run_id") or ""
    results = _validation_results(qualification)
    inputs = qualification.get("decision_inputs")
    expected = _number(qualification.get("expected_net_risk_reward"))
    if expected is None:
        expected = _number(qualification.get("net_risk_reward"))
    if expected is None:
        expected = _number(qualification.get("risk_reward"))
    evidence = rank_info[1] if rank_info else {name: 0.0 for name in RANK_FIELDS}
    configured = parse_weights(settings.ranking_weights)
    weights = {name: max(_number(configured.get(name)) or 0.0, 0.0) for name in RANK_FIELDS}
    return {
        "decision_stage": "FINAL",
        "decision": "NO_TRADE",
        "outcome": "NO_TRADE",
        "symbol": symbol,
        "rank": rank_info[0] if rank_info else None,
        "decision_timestamp": now.isoformat(),
        "decision_rule_version": settings.decision_rule_version,
        "strategy_rule_version": (
            qualification.get("strategy_rule_version") or settings.strategy_rule_version
        ),
        "strategy_signal_id": qualification.get("signal_id"),
        "strategy_decision_id": qualification.get("decision_id"),
        "signal_id": str(uuid5(NAMESPACE_URL, f"{run_id}:{symbol}")),
        "strategy_validation_results": results,
        "failed_conditions": [],
        "rejection_reason": None,
        "failed_condition": None,
        "entry_price": None,
        "planned_entry_price": _number(qualification.get("planned_entry_price"))
        or _number(qualification.get("entry_price")),
        "stop_loss": _number(qualification.get("stop_loss")),
        "take_profit": _number(qualification.get("take_profit")),
        "expected_net_risk_reward": expected,
        "net_risk_reward": None,
        "risk_reward": None,
        "approved_quantity": 0.0,
        "allocated_capital": 0.0,
        "risk_amount": 0.0,
        "estimated_fees": 0.0,
        "direction": "LONG",
        "decision_inputs": {
            "account": {
                "equity_usdt": account.equity_usdt,
                "available_usdt": account.available_usdt,
                "positions": list(account.positions),
                "pending_orders": list(account.pending_orders),
                "prices": dict(account.prices),
                "costs": asdict(account.costs),
            },
            "evidence": evidence,
            "ranking_score": rank_info[2] if rank_info else 0.0,
            "ranking_weights": weights,
            "strategy_decision_inputs": dict(inputs) if isinstance(inputs, dict) else {},
        },
    }
