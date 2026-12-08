from typing import Any

from temporalio import activity

from app.core.config import get_settings
from app.core.metrics import record_decision, track_activity
from app.features.exchanges.credentials import get_user_binance_client
from app.features.trading import repositories
from app.features.trading.decision_engine import AccountState, build_final_decisions
from app.features.trading.repositories import save_decision
from app.features.trading.strategy.risk import CostEstimate
from app.infrastructure.binance.errors import ExchangeError
from app.shared.database.session import SessionLocal


def _position_values(position: Any) -> dict[str, Any]:
    if isinstance(position, dict):
        return position
    return {
        "symbol": getattr(position, "symbol", None),
        "position_status": getattr(position, "position_status", None),
        "current_quantity": getattr(position, "current_quantity", None),
        "entry_price": getattr(position, "entry_price", None),
        "stop_loss": getattr(position, "stop_loss", None),
    }


@activity.defn
@track_activity("finalize_trade_decisions")
async def finalize_trade_decisions(payload: dict) -> dict:
    settings = get_settings()
    session = SessionLocal()
    try:
        user_id = str(payload["user_id"])
        run_id = payload.get("run_id")
        qualifications = [
            dict(item) for item in payload.get("qualifications", []) if isinstance(item, dict)
        ]
        for item in qualifications:
            item.setdefault("run_id", run_id)
            item.setdefault("user_id", user_id)

        errors: dict[str, str] = {}
        exchange = get_user_binance_client(session, user_id)
        try:
            equity = exchange.account_equity_usdt()
            available = exchange.available_usdt()
        except ExchangeError as exc:
            equity = 0.0
            available = 0.0
            errors["account"] = str(exc)

        try:
            positions = [
                _position_values(item)
                for item in repositories.list_open_positions(session, user_id) or []
            ]
        except Exception as exc:
            positions = []
            errors["positions"] = str(exc)
        try:
            pending_orders = exchange.open_orders() or []
        except ExchangeError as exc:
            pending_orders = []
            errors["open_orders"] = str(exc)

        prices: dict[str, float] = {}
        filters: dict[str, Any] = {}
        symbols = {
            str(item.get("symbol") or "")
            for item in qualifications
            if str(item.get("decision")) == "QUALIFIED"
        }
        for symbol in symbols:
            try:
                prices[symbol] = exchange.ask_price(symbol)
            except Exception as exc:
                errors[symbol] = str(exc)
            try:
                filters[symbol] = exchange.exchange_info(symbol)
            except Exception as exc:
                errors[f"{symbol}:filters"] = str(exc)

        account = AccountState(
            equity_usdt=equity,
            available_usdt=available,
            positions=list(positions),
            pending_orders=list(pending_orders),
            prices=prices,
            filters=filters,
            costs=CostEstimate(
                entry_fee=settings.binance_entry_fee,
                exit_fee=settings.binance_exit_fee,
                entry_slippage=settings.estimated_entry_slippage,
                exit_slippage=settings.estimated_exit_slippage,
            ),
        )
        decisions = build_final_decisions(qualifications, account, settings)
        for decision in decisions:
            record_decision(decision["decision"])
            decision["user_id"] = user_id
            decision["run_id"] = run_id
            inputs = decision.get("decision_inputs")
            if isinstance(inputs, dict) and isinstance(inputs.get("account"), dict):
                inputs["account"]["errors"] = dict(errors)
            saved = save_decision(session, str(run_id), user_id, decision)
            decision["decision_id"] = saved.id

        buy_count = sum(1 for decision in decisions if decision["decision"] == "BUY")
        return {
            "decisions": decisions,
            "buy_count": buy_count,
            "no_trade_count": len(decisions) - buy_count,
        }
    finally:
        session.close()
