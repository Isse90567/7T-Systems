from datetime import datetime
from decimal import Decimal
from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class WalletChallengeOut(BaseModel):
    message: str
    token: str


class WalletOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str | None = None
    user_id: str
    wallet_address: str | None = None
    wallet_network: str = "SOLANA"
    wallet_status: str = "DISCONNECTED"
    auto_trading_enabled: bool = False
    connected_at: datetime | None = None
    disconnected_at: datetime | None = None
    challenge: WalletChallengeOut | None = None


class ConnectWalletIn(BaseModel):
    wallet_address: str = Field(min_length=32, max_length=80)
    challenge_token: str = Field(min_length=20)
    signature: str = Field(min_length=20)


class BalanceOut(BaseModel):
    wallet_address: str
    lamports: int
    sol: Decimal


class TradingConfigOut(BaseModel):
    buy_amount_sol: Decimal
    max_slippage_percent: Decimal
    max_price_impact_percent: Decimal
    rule_version: str
    chain_id: str
    managed_by: str = "7T"


class ReadinessOut(BaseModel):
    ready: bool
    reasons: list[str]


class ExecutionAttemptOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    attempt_number: int
    transaction_signature: str | None = None
    status: str
    error_message: str | None = None
    blockhash: str | None = None
    created_at: datetime
    broadcasted_at: datetime | None = None
    confirmed_at: datetime | None = None


class VerificationOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    execution_id: str
    transaction_signature: str
    wallet_address: str
    token_address: str
    verification_status: str
    actual_sol_spent: Decimal | None = None
    actual_token_received: Decimal | None = None
    transaction_fee: Decimal | None = None
    block_slot: int | None = None
    block_time: datetime | None = None
    verified_at: datetime | None = None
    created_at: datetime


class ExecutionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    user_id: str
    token_address: str
    token_symbol: str
    token_name: str
    wallet_address: str
    chain_id: str
    buy_amount_sol: Decimal
    actual_sol_spent: Decimal | None = None
    actual_token_received: Decimal | None = None
    execution_price: Decimal | None = None
    slippage: Decimal | None = None
    status: str
    failure_reason: str | None = None
    discovery_event_id: str
    evaluation_id: str | None = None
    quote_id: str | None = None
    expected_token_amount: Decimal | None = None
    price_impact_percent: Decimal | None = None
    approval_expires_at: datetime | None = None
    created_at: datetime
    started_at: datetime | None = None
    completed_at: datetime | None = None
    attempts: list[ExecutionAttemptOut] = Field(default_factory=list)


class ExecutionDetailOut(ExecutionOut):
    verification: VerificationOut | None = None


class ApprovalIn(BaseModel):
    approval_token: str | None = Field(default=None, min_length=20)
    signed_transaction: str | None = Field(default=None, min_length=20)


class ApprovalOut(BaseModel):
    execution: ExecutionOut
    unsigned_transaction: str | None = None
    approval_token: str | None = None
    transaction_signature: str | None = None
    message: str


class TradingStatusOut(BaseModel):
    bot_status: str
    auto_trading_enabled: bool
    wallet: WalletOut | None
    readiness: ReadinessOut
    config: TradingConfigOut
    summary: dict[str, int]
    live_trading_enabled: bool
    web3_configured: bool


class EnvelopeOut(BaseModel):
    success: bool
    data: Any = None
    pagination: dict[str, int] | None = None


class DiscoveryFindingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    rule_code: str
    category: str
    result: str
    severity: str
    observed_value: Any = None
    expected_value: Any = None
    reason: str


class DiscoveryOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    chain_id: str
    token_address: str
    token_symbol: str
    token_name: str
    rule_version: str
    discovery_event_id: str
    decision: str
    evaluated_at: datetime
    expires_at: datetime
    summary: str
    findings: list[DiscoveryFindingOut] = Field(default_factory=list)
