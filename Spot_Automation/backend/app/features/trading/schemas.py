from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, field_validator


class PairOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    symbol: str
    base_asset: str
    quote_asset: str
    trading_status: str


class DecisionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    symbol: str
    decision_type: str
    entry_price: Decimal | None = None
    stop_loss: Decimal | None = None
    take_profit: Decimal | None = None
    risk_reward: Decimal | None = None
    rejection_reason: str | None = None
    failed_condition: str | None = None
    signal_id: str
    decision_timestamp: datetime
    decision_stage: str = "FINAL"
    rank: int | None = None
    strategy_signal_id: str | None = None
    strategy_decision_id: str | None = None
    approved_quantity: Decimal | None = None
    allocated_capital: Decimal | None = None
    risk_amount: Decimal | None = None
    estimated_fees: Decimal | None = None
    failed_conditions: Any | None = None
    validation_results: Any | None = None
    decision_inputs: Any | None = None
    rule_version: str | None = None

    @field_validator("decision_stage", mode="before")
    @classmethod
    def default_decision_stage(cls, value: Any) -> Any:
        return "FINAL" if value is None else value


class ExecutionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    decision_id: str
    symbol: str
    execution_status: str
    requested_quantity: Decimal
    filled_quantity: Decimal
    average_entry_price: Decimal | None = None
    actual_execution_price: Decimal | None = None
    binance_order_id: str | None = None
    execution_fee: Decimal | None = None
    error_details: str | None = None
    executed_at: datetime | None = None
    client_order_id: str | None = None
    remaining_quantity: Decimal | None = None
    completed_at: datetime | None = None
    reconciliation_status: str | None = None
    protection_status: str | None = None


class OrderOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    binance_order_id: str
    order_type: str
    order_side: str
    order_price: Decimal | None = None
    order_quantity: Decimal
    filled_quantity: Decimal
    order_status: str
    client_order_id: str | None = None


class PositionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    symbol: str
    entry_price: Decimal
    current_quantity: Decimal
    stop_loss: Decimal
    take_profit: Decimal
    unrealized_pnl: Decimal
    position_status: str
    opened_at: datetime
    user_id: str | None = None
    execution_id: str | None = None
    decision_id: str | None = None
    strategy_reference: str | None = None
    entry_fee: Decimal | None = None
    exit_fee: Decimal | None = None
    realized_pnl: Decimal | None = None
    remaining_quantity: Decimal | None = None
    protection_status: str | None = None
    protective_orders: Any | None = None
    reconciliation_status: str | None = None
    last_monitored_at: datetime | None = None
    closed_at: datetime | None = None


class PositionExitOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    position_id: str
    user_id: str | None = None
    symbol: str
    side: str = "SELL"
    quantity: Decimal | None = None
    average_price: Decimal | None = None
    fee: Decimal | None = None
    binance_order_id: str | None = None
    client_order_id: str | None = None
    realized_pnl: Decimal | None = None
    status: str = "PENDING"
    exit_timestamp: datetime | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None

    @field_validator("side", mode="before")
    @classmethod
    def default_side(cls, value: Any) -> Any:
        return "SELL" if value is None else value

    @field_validator("status", mode="before")
    @classmethod
    def default_status(cls, value: Any) -> Any:
        return "PENDING" if value is None else value


class DashboardOut(BaseModel):
    total_decisions: int
    total_executions: int
    open_positions: int
    last_decisions: list[DecisionOut]
