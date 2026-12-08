import math
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from temporalio import activity

from app.core.config import get_settings
from app.core.metrics import (
    record_execution,
    record_position,
    record_safety_issue,
    track_activity,
)
from app.features.exchanges.credentials import get_user_binance_client
from app.features.subscriptions.repositories import SubscriptionRepository
from app.features.trading.repositories import save_execution, save_order, save_position
from app.features.trading.strategy.errors import RejectedSetup
from app.features.trading.strategy.risk import CostEstimate, position_quantity
from app.infrastructure.binance.errors import ExchangeError
from app.shared.database.session import SessionLocal

TERMINAL_STATUSES = {"FILLED", "PARTIALLY_FILLED", "CANCELED", "EXPIRED", "REJECTED"}
KNOWN_STATUSES = TERMINAL_STATUSES | {"NEW"}
POLL_ATTEMPTS = 5


def _number(value: Any, default: float = 0.0) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    return number if math.isfinite(number) else default


def _strategy_reference(decision: dict[str, Any]) -> Any:
    return decision.get("strategy_reference") or {
        "signal_id": decision.get("signal_id"),
        "strategy_signal_id": decision.get("strategy_signal_id"),
        "strategy_decision_id": decision.get("strategy_decision_id"),
    }


def _strategy_reference_id(decision: dict[str, Any]) -> str | None:
    reference = _strategy_reference(decision)
    if isinstance(reference, str):
        return reference[:64]
    if isinstance(reference, dict):
        for key in ("strategy_decision_id", "decision_id", "strategy_signal_id", "signal_id"):
            value = reference.get(key) or decision.get(key)
            if value:
                return str(value)[:64]
    return None


def _heartbeat(details: dict[str, Any]) -> None:
    heartbeat = getattr(activity, "heartbeat", None)
    if callable(heartbeat):
        try:
            heartbeat(details)
        except RuntimeError:
            return


def _result(
    status: str,
    workflow_status: str,
    symbol: str,
    user_id: str | None,
    decision_id: str | None,
    signal_id: Any,
    settings: Any,
    *,
    order_id: str = "",
    client_order_id: str = "",
    requested_quantity: float = 0.0,
    filled_quantity: float = 0.0,
    remaining_quantity: float = 0.0,
    average_price: float = 0.0,
    fee: float = 0.0,
    stop_loss: Any = None,
    take_profit: Any = None,
    position_id: Any = None,
    strategy_reference: Any = None,
    reason: str | None = None,
) -> dict[str, Any]:
    result: dict[str, Any] = {
        "status": status,
        "symbol": symbol,
        "decision_id": decision_id,
        "signal_id": signal_id,
        "user_id": user_id,
        "order_id": order_id,
        "client_order_id": client_order_id,
        "requested_quantity": requested_quantity,
        "filled_quantity": filled_quantity,
        "remaining_quantity": remaining_quantity,
        "average_price": average_price,
        "fee": fee,
        "stop_loss": _number(stop_loss),
        "take_profit": _number(take_profit),
        "position_id": position_id,
        "strategy_reference": strategy_reference,
        "protection_status": "PENDING",
        "execution_rule_version": settings.execution_rule_version,
        "workflow_status": workflow_status,
    }
    if reason:
        result["reason"] = reason
    record_execution(status)
    return result


def _record_failure(
    session: Any,
    decision: dict[str, Any],
    user_id: str | None,
    quantity: float,
    reason: str,
    settings: Any,
    status: str = "REJECTED",
    client_order_id: str = "",
    order_id: str = "",
) -> None:
    now = datetime.now(UTC)
    execution = save_execution(
        session,
        {
            "decision_id": decision.get("decision_id"),
            "user_id": user_id,
            "symbol": decision.get("symbol"),
            "execution_status": status,
            "requested_quantity": Decimal(str(quantity)),
            "filled_quantity": Decimal("0"),
            "remaining_quantity": Decimal(str(quantity)),
            "client_order_id": client_order_id or None,
            "binance_order_id": order_id or None,
            "error_details": reason,
            "reconciliation_status": status if status == "RECONCILIATION_REQUIRED" else "NONE",
            "strategy_reference": _strategy_reference_id(decision),
            "protection_status": "PENDING",
            "protective_orders": [],
            "executed_at": now,
            "completed_at": now if status != "RECONCILIATION_REQUIRED" else None,
        },
    )
    if order_id:
        save_order(
            session,
            {
                "execution_id": execution.id,
                "binance_order_id": order_id,
                "client_order_id": client_order_id or None,
                "order_type": "MARKET",
                "order_side": "BUY",
                "order_price": None,
                "order_quantity": Decimal(str(quantity)),
                "filled_quantity": Decimal("0"),
                "order_status": status,
            },
        )


@activity.defn
@track_activity("execute_trade")
async def execute_trade(payload: dict) -> dict:
    raw_decision = payload.get("decision")
    decision: dict[str, Any] = raw_decision if isinstance(raw_decision, dict) else payload
    symbol = str(decision.get("symbol") or payload.get("symbol") or "")
    user_id = str(payload.get("user_id") or decision.get("user_id") or "")
    raw_decision_id = decision.get("decision_id") or payload.get("decision_id")
    decision_id = str(raw_decision_id) if raw_decision_id else None
    signal_id = decision.get("signal_id") or payload.get("signal_id")
    settings = get_settings()

    if decision.get("decision") != "BUY" or decision.get("decision_stage") != "FINAL":
        return {"status": "SKIPPED", "symbol": symbol}

    if not settings.live_trading_enabled:
        gate_reason = "Live trading is disabled until verification."
        if decision_id:
            session = SessionLocal()
            try:
                _record_failure(session, decision, user_id, 0.0, gate_reason, settings)
            finally:
                session.close()
        record_execution("SKIPPED_LIVE_DISABLED")
        return {
            "status": "SKIPPED_LIVE_DISABLED",
            "symbol": symbol,
            "reason": gate_reason,
            "decision_id": decision_id,
        }

    session = SessionLocal()
    try:
        exchange = get_user_binance_client(session, user_id)
        reference = _strategy_reference(decision)
        stop = _number(decision.get("stop_loss"))
        take_profit = _number(decision.get("take_profit"))

        def reject(
            reason: str,
            quantity: float = 0.0,
            status: str = "REJECTED",
            client_order_id: str = "",
            order_id: str = "",
        ) -> dict:
            _record_failure(
                session, decision, user_id, quantity, reason, settings, status, client_order_id,
                order_id,
            )
            if status == "RECONCILIATION_REQUIRED":
                record_safety_issue("order_reconciliation_required")
            workflow = (
                "RECONCILIATION_REQUIRED"
                if status == "RECONCILIATION_REQUIRED"
                else "REJECTED"
            )
            return _result(
                status,
                workflow,
                symbol,
                user_id,
                decision_id,
                signal_id,
                settings,
                order_id=order_id,
                client_order_id=client_order_id,
                requested_quantity=quantity,
                stop_loss=stop,
                take_profit=take_profit,
                strategy_reference=reference,
                reason=reason,
            )

        if SubscriptionRepository(session).get_active_subscription(user_id) is None:
            return reject("Active subscription is required.")

        entry = _number(decision.get("entry_price"))
        if entry <= 0 or stop <= 0 or stop >= entry:
            return reject("Decision price levels are invalid.")

        try:
            filters = exchange.exchange_info(symbol)
            ask = _number(exchange.ask_price(symbol), -1.0)
        except ExchangeError as exc:
            return reject(f"Binance pre-trade validation failed: {exc}")

        if (
            str(getattr(filters, "status", "TRADING")).upper() != "TRADING"
            or not getattr(filters, "is_spot_trading", True)
        ):
            return reject("Binance spot trading is unavailable for this pair.")

        deviation = abs(ask - entry) / entry * 100
        if (
            not math.isfinite(ask)
            or ask <= 0
            or deviation > settings.max_entry_deviation_pct + 1e-12
        ):
            return reject(f"Entry price deviation exceeds {settings.max_entry_deviation_pct}%.")

        costs = CostEstimate(
            entry_fee=settings.binance_entry_fee,
            exit_fee=settings.binance_exit_fee,
            entry_slippage=settings.estimated_entry_slippage,
            exit_slippage=settings.estimated_exit_slippage,
        )
        try:
            free, _locked = exchange.asset_balance("USDT")
            equity = exchange.account_equity_usdt()
            risk_quantity = position_quantity(
                equity,
                ask,
                stop,
                costs,
                filters,
                max_risk_pct=settings.risk_per_trade_pct / 100,
                max_notional_pct=1.0,
            )
        except (ExchangeError, RejectedSetup, ValueError, TypeError) as exc:
            return reject(f"Order quantity could not be calculated: {exc}")

        approved = _number(decision.get("approved_quantity"), math.inf)
        allocated = _number(decision.get("allocated_capital"), math.inf)
        max_qty = _number(getattr(filters, "max_qty", math.inf), math.inf)
        max_notional = _number(getattr(filters, "max_notional", math.inf), math.inf)
        step_size = _number(getattr(filters, "step_size", 0.0))
        unit_cost = ask * (1 + settings.binance_entry_fee + settings.estimated_entry_slippage)
        budget = min(allocated, free, max_notional)
        affordable = budget / unit_cost if unit_cost > 0 else 0.0
        quantity = min(approved, risk_quantity, affordable, max_qty)
        if step_size > 0:
            quantity = math.floor(quantity / step_size + 1e-9) * step_size
        quantity = round(quantity, 10)
        min_notional = max(
            settings.min_trade_notional_usdt, _number(getattr(filters, "min_notional", 0.0))
        )
        if quantity <= 0 or quantity * ask < min_notional:
            return reject("Order quantity is invalid.", quantity)

        client_order_id = f"v2-{decision_id or signal_id}"[:36]
        try:
            existing = exchange.order_status(symbol, client_order_id)
        except ExchangeError as exc:
            if exc.code != -2013:
                return reject(
                    f"Pre-submit order status could not be verified: {exc}",
                    quantity,
                    "RECONCILIATION_REQUIRED",
                    client_order_id,
                )
            existing = None

        if isinstance(existing, dict) and existing.get("orderId"):
            order = existing
        else:
            try:
                order = exchange.market_buy(symbol, quantity, client_order_id)
            except ExchangeError as place_error:
                try:
                    order = exchange.order_status(symbol, client_order_id)
                except ExchangeError as verify_error:
                    return reject(
                        f"Binance order placement failed: {place_error}; "
                        f"verification failed: {verify_error}",
                        quantity,
                        "RECONCILIATION_REQUIRED",
                        client_order_id,
                    )
                if not isinstance(order, dict) or not order.get("orderId"):
                    return reject(
                        f"Binance order placement failed and could not be verified: {place_error}",
                        quantity,
                        "RECONCILIATION_REQUIRED",
                        client_order_id,
                    )

        if not isinstance(order, dict) or not order.get("orderId"):
            return reject(
                "Binance order verification failed.",
                quantity,
                "RECONCILIATION_REQUIRED",
                client_order_id,
            )

        status = str(order.get("status") or "NEW").upper()
        if status not in KNOWN_STATUSES:
            return reject(
                f"Unknown Binance order status: {status}",
                quantity,
                "RECONCILIATION_REQUIRED",
                client_order_id,
                str(order.get("orderId") or ""),
            )

        for attempt in range(POLL_ATTEMPTS):
            if status in TERMINAL_STATUSES:
                break
            _heartbeat(
                {
                    "symbol": symbol,
                    "client_order_id": client_order_id,
                    "attempt": attempt + 1,
                }
            )
            try:
                order = exchange.order_status(symbol, client_order_id)
            except ExchangeError as exc:
                return reject(
                    f"Binance order status could not be verified: {exc}",
                    quantity,
                    "RECONCILIATION_REQUIRED",
                    client_order_id,
                )
            if not isinstance(order, dict) or not order.get("orderId"):
                return reject(
                    "Binance order status could not be verified.",
                    quantity,
                    "RECONCILIATION_REQUIRED",
                    client_order_id,
                )
            status = str(order.get("status") or "NEW").upper()

        status = str(order.get("status") or "NEW").upper()
        order_id = str(order.get("orderId") or "")
        if status not in KNOWN_STATUSES:
            return reject(
                f"Unknown Binance order status: {status}",
                quantity,
                "RECONCILIATION_REQUIRED",
                client_order_id,
                order_id,
            )

        filled = max(0.0, _number(order.get("executedQty")))
        quote_qty = max(0.0, _number(order.get("cummulativeQuoteQty")))
        average = quote_qty / filled if filled > 0 else 0.0
        remaining = max(0.0, quantity - filled)
        try:
            fee = max(0.0, _number(exchange.order_fees(symbol, order_id)))
        except (ExchangeError, TypeError, ValueError):
            fee = 0.0
        if not fee and quote_qty:
            fee = quote_qty * settings.binance_entry_fee

        terminal = status in TERMINAL_STATUSES
        execution_status = "SUBMITTED" if status == "NEW" else status
        reason: str | None = None
        if status in {"CANCELED", "REJECTED", "EXPIRED"}:
            reason = f"Binance order status: {status}"
        elif status == "FILLED" and filled <= 0:
            reason = "Binance order closed without a fill."

        now = datetime.now(UTC)
        execution = save_execution(
            session,
            {
                "decision_id": decision_id,
                "user_id": user_id,
                "symbol": symbol,
                "execution_status": execution_status,
                "requested_quantity": Decimal(str(quantity)),
                "filled_quantity": Decimal(str(filled)),
                "remaining_quantity": Decimal(str(remaining)),
                "average_entry_price": Decimal(str(average)),
                "actual_execution_price": Decimal(str(average)),
                "binance_order_id": order_id,
                "client_order_id": client_order_id,
                "execution_fee": Decimal(str(fee)),
                "entry_fee": Decimal(str(fee)),
                "exit_fee": Decimal("0"),
                "realized_pnl": Decimal("0"),
                "reconciliation_status": "NONE",
                "strategy_reference": reference,
                "protection_status": "PENDING",
                "protective_orders": [],
                "error_details": reason,
                "executed_at": now,
                "completed_at": now if terminal else None,
            },
        )
        save_order(
            session,
            {
                "execution_id": execution.id,
                "binance_order_id": order_id,
                "order_type": "MARKET",
                "order_side": "BUY",
                "order_price": None,
                "order_quantity": Decimal(str(quantity)),
                "filled_quantity": Decimal(str(filled)),
                "remaining_quantity": Decimal(str(remaining)),
                "order_status": execution_status,
                "client_order_id": client_order_id or None,
            },
        )

        position_id = None
        if filled > 0:
            position = save_position(
                session,
                {
                    "user_id": user_id,
                    "execution_id": execution.id,
                    "decision_id": decision_id,
                    "symbol": symbol,
                    "entry_price": Decimal(str(average)),
                    "current_quantity": Decimal(str(filled)),
                    "stop_loss": Decimal(str(stop)),
                    "take_profit": Decimal(str(take_profit)),
                    "unrealized_pnl": Decimal("0"),
                    "position_status": "OPEN",
                    "client_order_id": client_order_id or None,
                    "strategy_reference": _strategy_reference_id(decision),
                    "entry_fee": Decimal(str(fee)),
                    "exit_fee": Decimal("0"),
                    "realized_pnl": Decimal("0"),
                    "protection_status": "PENDING",
                    "protective_orders": [],
                },
            )
            position_id = getattr(position, "id", None)
            record_position(symbol)

        if status == "FILLED" and filled > 0:
            workflow_status = "FILLED"
        elif status in {"CANCELED", "REJECTED", "EXPIRED"} or filled <= 0:
            workflow_status = "REJECTED"
        else:
            workflow_status = "PARTIAL"
        return _result(
            execution_status,
            workflow_status,
            symbol,
            user_id,
            decision_id,
            signal_id,
            settings,
            order_id=order_id,
            client_order_id=client_order_id,
            requested_quantity=quantity,
            filled_quantity=filled,
            remaining_quantity=remaining,
            average_price=average,
            fee=fee,
            stop_loss=stop,
            take_profit=take_profit,
            position_id=position_id,
            strategy_reference=reference,
            reason=reason,
        )
    finally:
        session.close()
