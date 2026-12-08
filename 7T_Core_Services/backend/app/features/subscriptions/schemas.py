from datetime import datetime
from decimal import Decimal
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class InstallmentSchema(BaseModel):
    part: int
    duration_days: int
    amount: Decimal


class PlanSchema(BaseModel):
    plan_id: str
    name: str
    price: Decimal
    currency: str
    duration_days: int
    installments: list[InstallmentSchema]
    network: str
    status: str


class InstallmentCreate(BaseModel):
    part: int = Field(ge=1, le=3)
    duration_days: int = Field(ge=1)
    amount: Decimal = Field(ge=0)


class PlanCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    monthly_price: Decimal = Field(ge=0)
    description: str | None = None
    currency: str = "USDT"
    duration_days: int = Field(default=30, ge=1)
    network: str = "BSC"
    installments: list[InstallmentCreate] | None = None


class PlanUpdateRequest(BaseModel):
    name: str | None = Field(default=None, max_length=100)
    description: str | None = None
    monthly_price: Decimal | None = Field(default=None, ge=0)
    duration_days: int | None = Field(default=None, ge=1)
    network: str | None = None


class PlanStatusRequest(BaseModel):
    status: Literal["ACTIVE", "INACTIVE"]


class SubscriptionCreateRequest(BaseModel):
    plan_id: str


class SubscriptionSchema(BaseModel):
    subscription_id: str
    plan_id: str
    status: str


class SubscriptionMeSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    subscription_id: str
    plan_name: str
    status: str
    total_duration_days: int
    installments_paid: int
    installments_remaining: int
    next_payment_amount: Decimal
    currency: str
    network: str
    start_date: datetime | None = None
    end_date: datetime | None = None


class SubscriptionHistorySchema(BaseModel):
    subscription_id: str
    plan_id: str
    status: str
    start_date: datetime | None = None
    end_date: datetime | None = None
    created_at: datetime


class ChangePlanRequest(BaseModel):
    plan_id: str


class SubscriptionStatusSchema(BaseModel):
    subscription_id: str
    status: str


class PaymentInstructionRequest(BaseModel):
    subscription_id: str
    installment_number: int = Field(ge=1, le=3)


class PaymentSchema(BaseModel):
    payment_id: str
    amount: Decimal
    currency: str
    network: str
    token_contract: str
    receiving_address: str
    status: str


class PaymentVerifyRequest(BaseModel):
    transaction_hash: str = Field(min_length=1, max_length=100)


class PaymentVerifiedSchema(BaseModel):
    payment_id: str
    transaction_hash: str
    amount: Decimal
    currency: str
    network: str
    status: str


class PaymentListItem(BaseModel):
    payment_id: str
    subscription_id: str
    installment_id: str
    amount: Decimal
    currency: str
    network: str
    transaction_hash: str | None = None
    status: str
    created_at: datetime


class RefundRequest(BaseModel):
    reason: str = Field(min_length=1)


class RefundResponse(BaseModel):
    payment_id: str
    status: str


class InvoiceSchema(BaseModel):
    invoice_id: str
    subscription_id: str
    installment_number: int
    amount: Decimal
    currency: str
    status: str
    due_date: datetime
    paid_at: datetime | None = None
