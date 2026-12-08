import asyncio
from datetime import UTC, datetime
from decimal import Decimal, InvalidOperation
from typing import Any

from temporalio import activity

from app.core.config import get_settings
from app.core.metrics import record_reconciliation, record_safety_issue, track_activity
from app.features.exchanges.credentials import get_user_binance_client
from app.features.notifications.activities import create_notification
from app.features.trading.repositories import (
    get_position,
    list_exits,
    save_exit,
    update_position,
)
from app.shared.database.session import SessionLocal

TERMINAL_ORDER_STATUSES = {"FILLED", "PARTIALLY_FILLED", "CANCELED", "EXPIRED", "REJECTED"}
QUOTE_ASSETS = ("FDUSD", "USDT", "USDC", "BUSD", "TUSD", "EUR", "TRY", "BTC")
ZERO = Decimal("0")


def _decimal(value: Any, default: Decimal = ZERO) -> Decimal:
    if value is None or isinstance(value, bool) or value == "":
        return default
    try:
        parsed = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return default
    return parsed if parsed.is_finite() else default


def _base_asset(symbol: str) -> str:
    for quote in QUOTE_ASSETS:
        if symbol.endswith(quote) and len(symbol) > len(quote):
            return symbol[: -len(quote)]
    return symbol


def _oco_client_id(position_id: str) -> str:
    return f"oco-{position_id}"[:36]


def _exit_client_id(position_id: str) -> str:
    return f"exit-{position_id}"[:36]


def _position_quantities(position: Any) -> tuple[Decimal, Decimal]:
    current = _decimal(getattr(position, "current_quantity", None))
    remaining = _decimal(getattr(position, "remaining_quantity", None), default=current)
    if (
        remaining <= ZERO
        and current > ZERO
        and str(getattr(position, "position_status", "")) != "CLOSED"
    ):
        remaining = current
    return current, remaining


def _base_status(position: Any, remaining: Decimal, current: Decimal) -> str:
    status = str(getattr(position, "position_status", None) or "OPEN")
    if status == "CLOSED" or remaining <= ZERO:
        return "CLOSED"
    if status == "CLOSING":
        return "CLOSING"
    if status == "PARTIALLY_CLOSED" or remaining < current:
        return "PARTIALLY_CLOSED"
    return "OPEN"


def _verify_oco_orders(orders: Any, client_id: str) -> dict[str, Any]:
    if isinstance(orders, dict):
        orders = orders.get("orders", [])
    if not isinstance(orders, (list, tuple)):
        orders = []
    matched: dict[str, dict[str, Any]] = {}
    for order in orders:
        if not isinstance(order, dict):
            continue
        identifier = str(order.get("origClientOrderId") or order.get("clientOrderId") or "")
        if identifier == client_id:
            matched[str(order.get("type", "")).upper()] = order
    stop = matched.get("STOP_LOSS_LIMIT")
    take = matched.get("TAKE_PROFIT_LIMIT")
    return {
        "verified": stop is not None and take is not None,
        "stop_loss": stop,
        "take_profit": take,
        "matched_types": sorted(matched),
    }


def _protective_order_refs(protective_orders: Any) -> list[tuple[str | None, str | None]]:
    if not protective_orders:
        return []
    orders = (
        protective_orders.get("orders") or []
        if isinstance(protective_orders, dict)
        else protective_orders
    )
    refs: list[tuple[str | None, str | None]] = []
    seen: set[tuple[str, str]] = set()
    for order in orders:
        if not isinstance(order, dict):
            continue
        client_id = str(order.get("origClientOrderId") or order.get("clientOrderId") or "")
        order_id = str(order.get("orderId") or "")
        key = (client_id, order_id)
        if key in seen:
            continue
        seen.add(key)
        refs.append((client_id or None, order_id or None))
    return refs


async def _notify(
    user_id: str, related_id: str, title: str, message: str, priority: str = "HIGH"
) -> None:
    try:
        await create_notification(
            {
                "user_id": user_id,
                "notification_type": "TRADING_SAFETY",
                "related_id": related_id,
                "title": title,
                "message": message,
                "priority": priority,
            }
        )
    except Exception:
        return None


async def _protection_failure(
    session: Any, result: dict[str, Any], user_id: str, reason: str
) -> dict[str, Any]:
    result["protection_status"] = "FAILED"
    record_safety_issue("protection_failed")
    result["verification"] = {
        **result.get("verification", {}),
        "verified": False,
        "reason": reason,
    }
    update_position(session, result["position_id"], {"protection_status": "FAILED"})
    await _notify(
        user_id,
        result["position_id"],
        "Position protection failed",
        f"{result['symbol']} was not verified as protected: {reason}. "
        "No position closure was claimed.",
    )
    return result


async def _confirm_order(
    exchange: Any, symbol: str, client_id: str, order: dict[str, Any], order_id: str | None
) -> dict[str, Any] | None:
    for attempt in range(5):
        if str(order.get("status", "")).upper() in TERMINAL_ORDER_STATUSES:
            return order
        if attempt == 4:
            break
        await asyncio.sleep(1)
        try:
            order = exchange.order_status(symbol, client_id, order_id)
        except Exception:
            return None
        if not order:
            return None
    return None


@activity.defn
@track_activity("place_protective_orders")
async def place_protective_orders(payload: dict) -> dict:
    settings = get_settings()
    position_id = str(payload["position_id"])
    user_id = str(payload["user_id"])
    symbol = str(payload["symbol"])
    result: dict[str, Any] = {
        "position_id": position_id,
        "user_id": user_id,
        "symbol": symbol,
        "protection_status": "PENDING",
        "protective_orders": None,
        "verification": {"verified": False},
        "rule_version": payload.get("rule_version") or settings.execution_rule_version,
    }
    session = SessionLocal()
    try:
        if not settings.live_trading_enabled:
            update_position(session, position_id, {"protection_status": "DISABLED"})
            result["protection_status"] = "DISABLED"
            result["verification"] = {"verified": False, "live_trading_enabled": False}
            return result
        quantity = _decimal(payload.get("filled_quantity"))
        if quantity <= ZERO:
            return await _protection_failure(
                session, result, user_id, "Filled quantity is missing or invalid."
            )
        stop_loss = _decimal(payload.get("stop_loss"))
        take_profit = _decimal(payload.get("take_profit"))
        if stop_loss <= ZERO or take_profit <= ZERO:
            return await _protection_failure(
                session, result, user_id, "Stop loss or take profit is invalid."
            )
        oco_id = _oco_client_id(position_id)
        result["client_order_id"] = oco_id
        stop_limit_price = _decimal(payload.get("stop_limit_price"), default=stop_loss)
        exchange = get_user_binance_client(session, user_id)
        try:
            exchange.place_oco_order(
                symbol,
                float(quantity),
                float(stop_loss),
                float(stop_limit_price),
                float(take_profit),
                oco_id,
            )
        except Exception as exc:
            return await _protection_failure(session, result, user_id, str(exc))
        verification = _verify_oco_orders(exchange.open_orders(symbol) or [], oco_id)
        verification["live_trading_enabled"] = True
        result["verification"] = verification
        if not verification["verified"]:
            return await _protection_failure(
                session, result, user_id, "Binance did not confirm both OCO legs."
            )
        protective_orders = {
            "method": "EXCHANGE_OCO",
            "client_order_id": oco_id,
            "symbol": symbol,
            "quantity": str(quantity),
            "stop_loss": str(stop_loss),
            "take_profit": str(take_profit),
            "orders": [verification["stop_loss"], verification["take_profit"]],
        }
        update_position(
            session,
            position_id,
            {"protection_status": "ACTIVE", "protective_orders": protective_orders},
        )
        result["protection_status"] = "ACTIVE"
        result["protective_orders"] = protective_orders
        return result
    finally:
        session.close()


@activity.defn
@track_activity("reconcile_position")
async def reconcile_position(payload: dict) -> dict:
    settings = get_settings()
    position_id = str(payload["position_id"])
    user_id = str(payload.get("user_id") or "")
    symbol = str(payload.get("symbol") or "")
    result: dict[str, Any] = {
        "position_id": position_id,
        "user_id": user_id,
        "symbol": symbol,
        "status": "OPEN",
        "remaining_quantity": 0.0,
        "unrealized_pnl": 0.0,
        "protection_status": "PENDING",
        "reconciliation_status": "NONE",
        "live_trading_enabled": settings.live_trading_enabled,
        "open_orders": [],
    }
    session = SessionLocal()
    try:
        position = get_position(session, position_id)
        if position is None:
            result["status"] = "RECONCILIATION_REQUIRED"
            result["reason"] = "Position not found."
            return result
        current, remaining = _position_quantities(position)
        status = _base_status(position, remaining, current)
        result["remaining_quantity"] = float(remaining)
        result["protection_status"] = str(
            getattr(position, "protection_status", None) or "PENDING"
        )
        if not settings.live_trading_enabled:
            update_position(
                session,
                position_id,
                {
                    "remaining_quantity": remaining,
                    "position_status": status,
                    "reconciliation_status": "DISABLED",
                    "last_monitored_at": datetime.now(UTC),
                },
            )
            result["status"] = status
            result["reconciliation_status"] = "DISABLED"
            return result
        exchange = get_user_binance_client(session, user_id)
        try:
            free, locked = exchange.asset_balance(_base_asset(symbol))
            actual = _decimal(free) + _decimal(locked)
            orders = exchange.open_orders(symbol) or []
            ask = _decimal(exchange.ask_price(symbol))
        except Exception as exc:
            result["status"] = "RECONCILIATION_REQUIRED"
            result["reason"] = str(exc)
            update_position(
                session,
                position_id,
                {
                    "reconciliation_status": "RECONCILIATION_REQUIRED",
                    "last_monitored_at": datetime.now(UTC),
                },
            )
            await _notify(
                user_id,
                position_id,
                "Position monitoring failed",
                f"{symbol} could not be reconciled with Binance: {exc}.",
            )
            return result
        if not isinstance(orders, (list, tuple)):
            orders = []
        result["open_orders"] = orders
        tolerance = Decimal("0.00000001")
        original_remaining = remaining
        difference = actual - remaining
        if abs(difference) <= tolerance:
            status = _base_status(position, remaining, current)
            reconciliation_status = "RECONCILED"
        elif ZERO < actual < remaining:
            remaining = actual
            status = "PARTIALLY_CLOSED"
            reconciliation_status = "MISMATCH"
        else:
            status = "RECONCILIATION_REQUIRED"
            reconciliation_status = "MISMATCH"
        entry = _decimal(getattr(position, "entry_price", None))
        unrealized = (ask - entry) * remaining - ask * remaining * _decimal(
            settings.binance_exit_fee
        )
        protection_missing = result["protection_status"] != "ACTIVE"
        update_position(
            session,
            position_id,
            {
                "remaining_quantity": remaining,
                "position_status": status,
                "unrealized_pnl": unrealized,
                "reconciliation_status": reconciliation_status,
                "last_monitored_at": datetime.now(UTC),
            },
        )
        if reconciliation_status == "MISMATCH":
            await _notify(
                user_id,
                position_id,
                "Position quantity discrepancy",
                f"{symbol} Binance balance {actual} differs from managed quantity "
                f"{original_remaining}.",
            )
        if protection_missing:
            record_safety_issue("unprotected_position")
            await _notify(
                user_id,
                position_id,
                "Unprotected open position",
                f"{symbol} has no verified exchange-side protective orders.",
            )
        result.update(
            {
                "status": status,
                "remaining_quantity": float(remaining),
                "binance_quantity": float(actual),
                "unrealized_pnl": float(unrealized),
                "reconciliation_status": reconciliation_status,
                "protection_missing": protection_missing,
            }
        )
        record_reconciliation(reconciliation_status)
        return result
    finally:
        session.close()


@activity.defn
@track_activity("close_position")
async def close_position(payload: dict) -> dict:
    settings = get_settings()
    position_id = str(payload["position_id"])
    user_id = str(payload.get("user_id") or "")
    symbol = str(payload.get("symbol") or "")
    client_id = _exit_client_id(position_id)
    result: dict[str, Any] = {
        "position_id": position_id,
        "user_id": user_id,
        "symbol": symbol,
        "status": "PENDING",
        "client_order_id": client_id,
        "rule_version": payload.get("rule_version") or settings.execution_rule_version,
        "protective_orders_cancelled": [],
        "exit": None,
    }
    if not settings.live_trading_enabled:
        result["status"] = "SKIPPED_LIVE_DISABLED"
        return result
    session = SessionLocal()
    try:
        position = get_position(session, position_id)
        if position is None:
            result["status"] = "RECONCILIATION_REQUIRED"
            result["reason"] = "Position not found."
            return result
        current, remaining = _position_quantities(position)
        if str(getattr(position, "position_status", "")) == "CLOSED" or remaining <= ZERO:
            result["status"] = "CLOSED"
            result["remaining_quantity"] = 0.0
            return result
        for existing_exit in list_exits(session, user_id, position_id):
            if str(getattr(existing_exit, "client_order_id", "") or "") != client_id:
                continue
            exit_quantity = _decimal(getattr(existing_exit, "quantity", None))
            result["status"] = (
                "CLOSED" if remaining - exit_quantity <= ZERO else "PARTIALLY_CLOSED"
            )
            result["exit"] = {
                "id": getattr(existing_exit, "id", None),
                "status": getattr(existing_exit, "status", None),
            }
            result["remaining_quantity"] = float(max(remaining - exit_quantity, ZERO))
            return result
        exchange = get_user_binance_client(session, user_id)
        order: dict[str, Any] | None
        try:
            order = exchange.order_status(symbol, client_id)
        except Exception as exc:
            result["status"] = "RECONCILIATION_REQUIRED"
            result["reason"] = f"Exit order status could not be verified: {exc}"
            update_position(session, position_id, {"reconciliation_status": "UNKNOWN_ORDER"})
            return result
        if not order or not order.get("orderId"):
            for order_client_id, order_id in _protective_order_refs(
                getattr(position, "protective_orders", None)
            ):
                try:
                    if order_client_id:
                        exchange.cancel_order(symbol, client_order_id=order_client_id)
                    else:
                        exchange.cancel_order(symbol, order_id=order_id)
                    result["protective_orders_cancelled"].append(order_client_id or order_id)
                except Exception as exc:
                    result["protective_orders_cancelled"].append({"error": str(exc)})
            free, _ = exchange.asset_balance(_base_asset(symbol))
            available = _decimal(free)
            if available <= ZERO:
                result["status"] = "RECONCILIATION_REQUIRED"
                result["reason"] = "Binance balance is zero; no SELL was submitted."
                update_position(session, position_id, {"reconciliation_status": "BALANCE_MISMATCH"})
                return result
            sell_quantity = min(remaining, available)
            update_position(session, position_id, {"position_status": "CLOSING"})
            try:
                order = exchange.market_sell(symbol, float(sell_quantity), client_id)
            except Exception as exc:
                try:
                    order = exchange.order_status(symbol, client_id)
                except Exception:
                    order = None
                if not order or not order.get("orderId"):
                    result["status"] = "RECONCILIATION_REQUIRED"
                    result["reason"] = f"SELL submission outcome is unknown: {exc}"
                    update_position(
                        session, position_id, {"reconciliation_status": "UNKNOWN_ORDER"}
                    )
                    return result
        order_id = str(order.get("orderId") or "")
        confirmed = await _confirm_order(exchange, symbol, client_id, order, order_id)
        if confirmed is None:
            result["status"] = "RECONCILIATION_REQUIRED"
            result["reason"] = "Exit order did not reach a confirmed Binance status."
            update_position(session, position_id, {"reconciliation_status": "UNKNOWN_ORDER"})
            await _notify(
                user_id,
                position_id,
                "Exit order unconfirmed",
                f"The {symbol} SELL order could not be confirmed; no replacement was submitted.",
            )
            return result
        status = str(confirmed.get("status", "")).upper()
        filled = _decimal(confirmed.get("executedQty"))
        quote_quantity = _decimal(confirmed.get("cummulativeQuoteQty"))
        exchange_fee = _decimal(exchange.order_fees(symbol, order_id)) if order_id else ZERO
        average_price = quote_quantity / filled if filled > ZERO and quote_quantity > ZERO else ZERO
        exit_fee = (
            exchange_fee
            if exchange_fee > ZERO
            else _decimal(settings.binance_exit_fee) * quote_quantity
        )
        entry_price = _decimal(getattr(position, "entry_price", None))
        entry_fee = _decimal(getattr(position, "entry_fee", None))
        realized = ZERO
        if status in ("FILLED", "PARTIALLY_FILLED") and filled > ZERO:
            prorated_entry_fee = entry_fee * filled / current if current > ZERO else entry_fee
            realized = (average_price - entry_price) * filled - prorated_entry_fee - exit_fee
        exit_record = save_exit(
            session,
            {
                "position_id": position_id,
                "user_id": user_id,
                "symbol": symbol,
                "side": "SELL",
                "quantity": filled,
                "average_price": average_price,
                "fee": exit_fee,
                "binance_order_id": order_id or None,
                "client_order_id": client_id,
                "realized_pnl": realized,
                "status": status,
                "exit_timestamp": datetime.now(UTC),
            },
        )
        remaining_after = max(remaining - filled, ZERO)
        if status in ("FILLED", "PARTIALLY_FILLED") and filled > ZERO:
            final_status = "CLOSED" if remaining_after <= ZERO else "PARTIALLY_CLOSED"
            values: dict[str, Any] = {
                "position_status": final_status,
                "remaining_quantity": remaining_after,
                "realized_pnl": _decimal(getattr(position, "realized_pnl", None)) + realized,
                "exit_fee": _decimal(getattr(position, "exit_fee", None)) + exit_fee,
                "reconciliation_status": "RECONCILED",
                "last_monitored_at": datetime.now(UTC),
            }
            if final_status == "CLOSED":
                values["closed_at"] = datetime.now(UTC)
        else:
            final_status = "RECONCILIATION_REQUIRED"
            values = {
                "position_status": final_status,
                "reconciliation_status": "UNKNOWN_ORDER",
                "last_monitored_at": datetime.now(UTC),
            }
            await _notify(
                user_id,
                position_id,
                "Exit order rejected",
                f"The {symbol} SELL order ended with status {status}.",
            )
        update_position(session, position_id, values)
        result.update(
            {
                "status": final_status,
                "filled_quantity": float(filled),
                "average_price": float(average_price),
                "exit_fee": float(exit_fee),
                "realized_pnl": float(realized),
                "remaining_quantity": float(remaining_after),
                "exit": {
                    "id": getattr(exit_record, "id", None),
                    "status": status,
                    "binance_order_id": order_id or None,
                    "client_order_id": client_id,
                },
            }
        )
        return result
    finally:
        session.close()
