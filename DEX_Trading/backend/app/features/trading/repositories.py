from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.features.trading.models import ExecutionAttempt, TradeExecution, UserTradingAccount


def get_account(db: Session, user_id: str) -> UserTradingAccount | None:
    return db.scalar(select(UserTradingAccount).where(UserTradingAccount.user_id == user_id))


def save_account(db: Session, user_id: str, wallet_address: str) -> UserTradingAccount:
    account = get_account(db, user_id)
    now = datetime.now().astimezone()
    if account is None:
        account = UserTradingAccount(user_id=user_id, wallet_address=wallet_address)
        db.add(account)
    account.wallet_address = wallet_address
    account.wallet_network = "SOLANA"
    account.wallet_status = "CONNECTED"
    account.connected_at = now
    account.disconnected_at = None
    db.commit()
    db.refresh(account)
    return account


def disconnect_account(db: Session, account: UserTradingAccount) -> UserTradingAccount:
    account.wallet_status = "DISCONNECTED"
    account.auto_trading_enabled = False
    account.disconnected_at = datetime.now().astimezone()
    db.commit()
    db.refresh(account)
    return account


def set_auto_trading(db: Session, account: UserTradingAccount, enabled: bool) -> UserTradingAccount:
    account.auto_trading_enabled = enabled
    db.commit()
    db.refresh(account)
    return account


def enabled_accounts(db: Session) -> list[UserTradingAccount]:
    return list(
        db.scalars(
            select(UserTradingAccount).where(
                UserTradingAccount.wallet_status == "CONNECTED",
                UserTradingAccount.auto_trading_enabled.is_(True),
            )
        ).all()
    )


def create_execution(db: Session, payload: dict[str, Any]) -> tuple[TradeExecution, bool]:
    existing = db.scalar(
        select(TradeExecution).where(TradeExecution.idempotency_key == payload["idempotency_key"])
    )
    if existing is not None:
        return existing, False
    execution = TradeExecution(**payload)
    db.add(execution)
    db.commit()
    db.refresh(execution)
    return execution, True


def get_execution(db: Session, execution_id: str) -> TradeExecution | None:
    return db.get(TradeExecution, execution_id)


def update_execution(
    db: Session, execution: TradeExecution, values: dict[str, Any]
) -> TradeExecution:
    for key, value in values.items():
        setattr(execution, key, value)
    db.commit()
    db.refresh(execution)
    return execution


def list_executions(
    db: Session,
    user_id: str,
    status: str | None,
    token: str | None,
    start_date: datetime | None,
    end_date: datetime | None,
    offset: int,
    limit: int,
) -> tuple[list[TradeExecution], int]:
    query = select(TradeExecution).where(TradeExecution.user_id == user_id)
    count_query = (
        select(func.count()).select_from(TradeExecution).where(TradeExecution.user_id == user_id)
    )
    for condition in (
        TradeExecution.status == status if status else None,
        or_(
            TradeExecution.token_symbol.ilike(f"%{token}%"),
            TradeExecution.token_address == token,
        )
        if token
        else None,
        TradeExecution.created_at >= start_date if start_date else None,
        TradeExecution.created_at <= end_date if end_date else None,
    ):
        if condition is not None:
            query = query.where(condition)
            count_query = count_query.where(condition)
    total = int(db.scalar(count_query) or 0)
    rows = list(
        db.scalars(
            query.order_by(TradeExecution.created_at.desc()).offset(offset).limit(limit)
        ).all()
    )
    return rows, total


def add_attempt(db: Session, execution: TradeExecution, values: dict[str, Any]) -> ExecutionAttempt:
    number = (
        int(
            db.scalar(
                select(func.count())
                .select_from(ExecutionAttempt)
                .where(ExecutionAttempt.execution_id == execution.id)
            )
            or 0
        )
        + 1
    )
    attempt = ExecutionAttempt(execution_id=execution.id, attempt_number=number, **values)
    db.add(attempt)
    db.commit()
    db.refresh(attempt)
    return attempt


def update_attempt(
    db: Session, attempt: ExecutionAttempt, values: dict[str, Any]
) -> ExecutionAttempt:
    for key, value in values.items():
        setattr(attempt, key, value)
    db.commit()
    db.refresh(attempt)
    return attempt


def pending_executions(db: Session, user_id: str) -> list[TradeExecution]:
    return list(
        db.scalars(
            select(TradeExecution)
            .where(
                TradeExecution.user_id == user_id,
                TradeExecution.status.in_(
                    ("AWAITING_APPROVAL", "AWAITING_SIGNATURE", "PROCESSING")
                ),
            )
            .order_by(TradeExecution.created_at.desc())
        ).all()
    )


def summary_counts(db: Session, user_id: str) -> dict[str, int]:
    rows = db.execute(
        select(TradeExecution.status, func.count())
        .where(TradeExecution.user_id == user_id)
        .group_by(TradeExecution.status)
    ).all()
    counts = {str(status): int(count) for status, count in rows}
    return {
        "total": sum(counts.values()),
        "successful": counts.get("SUCCESS", 0),
        "failed": counts.get("FAILED", 0),
        "pending": counts.get("PENDING", 0)
        + counts.get("AWAITING_APPROVAL", 0)
        + counts.get("AWAITING_SIGNATURE", 0)
        + counts.get("PROCESSING", 0),
        "tokens_purchased": counts.get("SUCCESS", 0),
    }


def to_decimal(value: Any) -> Decimal | None:
    if value is None or value == "":
        return None
    try:
        return Decimal(str(value))
    except Exception:
        return None
