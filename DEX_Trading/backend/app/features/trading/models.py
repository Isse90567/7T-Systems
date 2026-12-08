from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import (
    Boolean,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.shared.database.base import Base, TimestampMixin, UUIDMixin


class UserTradingAccount(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "user_trading_accounts"
    __table_args__ = (
        UniqueConstraint("user_id", name="uq_user_trading_accounts_user"),
        Index("ix_user_trading_accounts_wallet", "wallet_address"),
        Index("ix_user_trading_accounts_status", "wallet_status"),
    )

    user_id: Mapped[str] = mapped_column(String(100), nullable=False)
    wallet_address: Mapped[str] = mapped_column(String(80), nullable=False)
    wallet_network: Mapped[str] = mapped_column(String(20), nullable=False, default="SOLANA")
    wallet_status: Mapped[str] = mapped_column(String(20), nullable=False, default="CONNECTED")
    auto_trading_enabled: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    connected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    disconnected_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class TradeExecution(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "trade_executions"
    __table_args__ = (
        UniqueConstraint("idempotency_key", name="uq_trade_executions_idempotency"),
        Index("ix_trade_executions_user", "user_id"),
        Index("ix_trade_executions_token", "token_address"),
        Index("ix_trade_executions_status", "status"),
        Index("ix_trade_executions_created", "created_at"),
    )

    user_id: Mapped[str] = mapped_column(String(100), nullable=False)
    token_address: Mapped[str] = mapped_column(String(80), nullable=False)
    token_symbol: Mapped[str] = mapped_column(String(40), nullable=False, default="")
    token_name: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    wallet_address: Mapped[str] = mapped_column(String(80), nullable=False)
    chain_id: Mapped[str] = mapped_column(String(20), nullable=False, default="CT_501")
    buy_amount_sol: Mapped[Decimal] = mapped_column(Numeric(20, 9), nullable=False)
    actual_sol_spent: Mapped[Decimal | None] = mapped_column(Numeric(20, 9), nullable=True)
    actual_token_received: Mapped[Decimal | None] = mapped_column(Numeric(38, 18), nullable=True)
    execution_price: Mapped[Decimal | None] = mapped_column(Numeric(38, 18), nullable=True)
    slippage: Mapped[Decimal | None] = mapped_column(Numeric(20, 9), nullable=True)
    status: Mapped[str] = mapped_column(String(24), nullable=False, default="PENDING")
    failure_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    discovery_event_id: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    evaluation_id: Mapped[str | None] = mapped_column(
        ForeignKey("token_evaluations.id"), nullable=True, index=True
    )
    idempotency_key: Mapped[str] = mapped_column(String(200), nullable=False)
    quote_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    expected_token_amount: Mapped[Decimal | None] = mapped_column(Numeric(38, 18), nullable=True)
    price_impact_percent: Mapped[Decimal | None] = mapped_column(Numeric(12, 4), nullable=True)
    approval_expires_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    attempts: Mapped[list["ExecutionAttempt"]] = relationship(
        back_populates="execution", cascade="all, delete-orphan", lazy="selectin"
    )


class ExecutionAttempt(Base, UUIDMixin):
    __tablename__ = "execution_attempts"
    __table_args__ = (
        UniqueConstraint("execution_id", "attempt_number", name="uq_execution_attempts_number"),
        UniqueConstraint("transaction_signature", name="uq_execution_attempts_signature"),
        Index("ix_execution_attempts_execution", "execution_id"),
        Index("ix_execution_attempts_status", "status"),
    )

    execution_id: Mapped[str] = mapped_column(
        ForeignKey("trade_executions.id", ondelete="CASCADE"), nullable=False
    )
    attempt_number: Mapped[int] = mapped_column(Integer, nullable=False)
    transaction_signature: Mapped[str | None] = mapped_column(String(200), nullable=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="CREATED")
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
    blockhash: Mapped[str | None] = mapped_column(String(120), nullable=True)
    quote_id: Mapped[str | None] = mapped_column(String(120), nullable=True)
    prepared_transaction: Mapped[Any | None] = mapped_column(JSONB, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    broadcasted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    execution: Mapped[TradeExecution] = relationship(back_populates="attempts")
