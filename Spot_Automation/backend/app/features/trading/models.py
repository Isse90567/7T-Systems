from datetime import datetime
from decimal import Decimal
from typing import Any

from sqlalchemy import DateTime, ForeignKey, Integer, Numeric, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.shared.database.base import Base, TimestampMixin, UUIDMixin


class TradingPair(Base, UUIDMixin):
    __tablename__ = "trading_pairs"

    symbol: Mapped[str] = mapped_column(String(20), nullable=False, unique=True, index=True)
    internal_asset_id: Mapped[str] = mapped_column(String(20), nullable=False)
    base_asset: Mapped[str] = mapped_column(String(10), nullable=False)
    quote_asset: Mapped[str] = mapped_column(String(10), nullable=False)
    provider_market_id: Mapped[str | None] = mapped_column(String(80), nullable=True)
    provider_symbol: Mapped[str | None] = mapped_column(String(40), nullable=True)
    supported_timeframes: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    trading_status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="ACTIVE", index=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class WorkflowRun(Base, UUIDMixin):
    __tablename__ = "workflow_runs"

    user_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    symbol: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    workflow_status: Mapped[str] = mapped_column(String(20), nullable=False, default="RUNNING")
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    error_details: Mapped[str | None] = mapped_column(Text, nullable=True)


class MarketAnalysisResult(Base, UUIDMixin):
    __tablename__ = "market_analysis_results"
    __table_args__ = (
        UniqueConstraint(
            "workflow_run_id", "symbol", "timeframe", name="uq_market_analysis_run_symbol_timeframe"
        ),
    )

    workflow_run_id: Mapped[str] = mapped_column(
        ForeignKey("workflow_runs.id"), nullable=False, index=True
    )
    symbol: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    timeframe: Mapped[str] = mapped_column(String(10), nullable=False)
    ema_9: Mapped[Decimal | None] = mapped_column(Numeric(18, 8), nullable=True)
    ema_21: Mapped[Decimal | None] = mapped_column(Numeric(18, 8), nullable=True)
    rsi_14: Mapped[Decimal | None] = mapped_column(Numeric(18, 8), nullable=True)
    market_structure: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    support_zone: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    resistance_zones: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    reversal_pattern: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    analysis_score: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    data_quality_status: Mapped[str | None] = mapped_column(String(30), nullable=True, index=True)
    decision_inputs: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    analysis_timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class TradingDecisionModel(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "trading_decisions"
    __table_args__ = (UniqueConstraint("signal_id", name="uq_trading_decision_signal"),)

    user_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    workflow_run_id: Mapped[str] = mapped_column(
        ForeignKey("workflow_runs.id"), nullable=False, index=True
    )
    symbol: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    decision_type: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    entry_price: Mapped[Decimal | None] = mapped_column(Numeric(18, 8), nullable=True)
    stop_loss: Mapped[Decimal | None] = mapped_column(Numeric(18, 8), nullable=True)
    take_profit: Mapped[Decimal | None] = mapped_column(Numeric(18, 8), nullable=True)
    risk_reward: Mapped[Decimal | None] = mapped_column(Numeric(18, 8), nullable=True)
    rejection_reason: Mapped[str | None] = mapped_column(Text, nullable=True)
    failed_condition: Mapped[str | None] = mapped_column(String(100), nullable=True)
    signal_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    decision_timestamp: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False, index=True
    )
    decision_stage: Mapped[str] = mapped_column(
        String(20), nullable=False, default="FINAL", index=True
    )
    rank: Mapped[int | None] = mapped_column(Integer, nullable=True)
    strategy_signal_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    strategy_decision_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    approved_quantity: Mapped[Decimal | None] = mapped_column(Numeric(18, 8), nullable=True)
    allocated_capital: Mapped[Decimal | None] = mapped_column(Numeric(18, 8), nullable=True)
    risk_amount: Mapped[Decimal | None] = mapped_column(Numeric(18, 8), nullable=True)
    estimated_fees: Mapped[Decimal | None] = mapped_column(Numeric(18, 8), nullable=True)
    failed_conditions: Mapped[list[Any] | None] = mapped_column(JSONB, nullable=True)
    validation_results: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    decision_inputs: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    rule_version: Mapped[str | None] = mapped_column(String(40), nullable=True)


class TradeExecution(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "trade_executions"
    __table_args__ = (UniqueConstraint("decision_id", name="uq_execution_decision"),)

    decision_id: Mapped[str] = mapped_column(
        ForeignKey("trading_decisions.id"), nullable=False, index=True
    )
    user_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    symbol: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    execution_status: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    requested_quantity: Mapped[Decimal] = mapped_column(Numeric(18, 8), nullable=False)
    filled_quantity: Mapped[Decimal] = mapped_column(Numeric(18, 8), nullable=False, default=0)
    average_entry_price: Mapped[Decimal | None] = mapped_column(Numeric(18, 8), nullable=True)
    actual_execution_price: Mapped[Decimal | None] = mapped_column(Numeric(18, 8), nullable=True)
    binance_order_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    execution_fee: Mapped[Decimal | None] = mapped_column(Numeric(18, 8), nullable=True)
    error_details: Mapped[str | None] = mapped_column(Text, nullable=True)
    executed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    client_order_id: Mapped[str | None] = mapped_column(
        String(36), nullable=True, index=True, unique=True
    )
    remaining_quantity: Mapped[Decimal] = mapped_column(
        Numeric(18, 8), nullable=False, default=0
    )
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    reconciliation_status: Mapped[str] = mapped_column(
        String(30), nullable=False, default="NONE"
    )
    protection_status: Mapped[str] = mapped_column(
        String(30), nullable=False, default="PENDING"
    )


class TradeOrder(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "trade_orders"
    __table_args__ = (UniqueConstraint("execution_id", name="uq_trade_order_execution"),)

    execution_id: Mapped[str] = mapped_column(
        ForeignKey("trade_executions.id"), nullable=False, index=True
    )
    binance_order_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    order_type: Mapped[str] = mapped_column(String(20), nullable=False)
    order_side: Mapped[str] = mapped_column(String(10), nullable=False)
    order_price: Mapped[Decimal | None] = mapped_column(Numeric(18, 8), nullable=True)
    order_quantity: Mapped[Decimal] = mapped_column(Numeric(18, 8), nullable=False)
    filled_quantity: Mapped[Decimal] = mapped_column(Numeric(18, 8), nullable=False, default=0)
    order_status: Mapped[str] = mapped_column(String(20), nullable=False)
    client_order_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)


class OpenPosition(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "open_positions"
    __table_args__ = (UniqueConstraint("execution_id", name="uq_open_position_execution"),)

    user_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    execution_id: Mapped[str] = mapped_column(
        ForeignKey("trade_executions.id"), nullable=False, index=True
    )
    symbol: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    entry_price: Mapped[Decimal] = mapped_column(Numeric(18, 8), nullable=False)
    current_quantity: Mapped[Decimal] = mapped_column(Numeric(18, 8), nullable=False)
    stop_loss: Mapped[Decimal] = mapped_column(Numeric(18, 8), nullable=False)
    take_profit: Mapped[Decimal] = mapped_column(Numeric(18, 8), nullable=False)
    unrealized_pnl: Mapped[Decimal] = mapped_column(Numeric(18, 8), nullable=False, default=0)
    position_status: Mapped[str] = mapped_column(String(20), nullable=False, default="OPEN")
    opened_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    decision_id: Mapped[str | None] = mapped_column(
        ForeignKey("trading_decisions.id"), nullable=True, index=True
    )
    strategy_reference: Mapped[str | None] = mapped_column(String(64), nullable=True)
    entry_fee: Mapped[Decimal | None] = mapped_column(Numeric(18, 8), nullable=True)
    exit_fee: Mapped[Decimal | None] = mapped_column(Numeric(18, 8), nullable=True)
    realized_pnl: Mapped[Decimal | None] = mapped_column(Numeric(18, 8), nullable=True)
    remaining_quantity: Mapped[Decimal] = mapped_column(
        Numeric(18, 8), nullable=False, default=0
    )
    protection_status: Mapped[str] = mapped_column(
        String(30), nullable=False, default="PENDING"
    )
    protective_orders: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    reconciliation_status: Mapped[str] = mapped_column(
        String(30), nullable=False, default="NONE"
    )
    last_monitored_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class PositionExit(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "position_exits"

    position_id: Mapped[str] = mapped_column(
        ForeignKey("open_positions.id"), nullable=False, index=True
    )
    user_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    symbol: Mapped[str] = mapped_column(String(20), nullable=False, index=True)
    side: Mapped[str] = mapped_column(String(10), nullable=False, default="SELL")
    quantity: Mapped[Decimal] = mapped_column(Numeric(18, 8), nullable=False)
    average_price: Mapped[Decimal | None] = mapped_column(Numeric(18, 8), nullable=True)
    fee: Mapped[Decimal | None] = mapped_column(Numeric(18, 8), nullable=True)
    binance_order_id: Mapped[str | None] = mapped_column(String(64), nullable=True, index=True)
    client_order_id: Mapped[str | None] = mapped_column(String(36), nullable=True, index=True)
    realized_pnl: Mapped[Decimal | None] = mapped_column(Numeric(18, 8), nullable=True)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="PENDING")
    exit_timestamp: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
