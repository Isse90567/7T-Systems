from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    BigInteger,
    Boolean,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.shared.database.base import Base, TimestampMixin, UUIDMixin


class SubscriptionPlan(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "subscription_plans"

    name: Mapped[str] = mapped_column(String(100), nullable=False)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    monthly_price: Mapped[Decimal] = mapped_column(Numeric(18, 8), nullable=False)
    currency: Mapped[str] = mapped_column(String(10), nullable=False, default="USDT")
    duration_days: Mapped[int] = mapped_column(Integer, nullable=False, default=30)
    network: Mapped[str] = mapped_column(String(20), nullable=False, default="BSC")
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)


class SubscriptionInstallment(Base, UUIDMixin):
    __tablename__ = "subscription_installments"
    __table_args__ = (
        UniqueConstraint("plan_id", "installment_number", name="uq_installment_plan_part"),
    )

    plan_id: Mapped[str] = mapped_column(
        ForeignKey("subscription_plans.id"), nullable=False, index=True
    )
    installment_number: Mapped[int] = mapped_column(Integer, nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 8), nullable=False)
    duration_days: Mapped[int] = mapped_column(Integer, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class UserSubscription(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "user_subscriptions"

    user_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    plan_id: Mapped[str] = mapped_column(
        ForeignKey("subscription_plans.id"), nullable=False, index=True
    )
    subscription_status: Mapped[str] = mapped_column(
        String(30), nullable=False, default="PENDING_PAYMENT", index=True
    )
    current_installment: Mapped[int] = mapped_column(Integer, nullable=False, default=1)
    installments_paid: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    start_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    end_date: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)


class SubscriptionPayment(Base, UUIDMixin):
    __tablename__ = "subscription_payments"

    subscription_id: Mapped[str] = mapped_column(
        ForeignKey("user_subscriptions.id"), nullable=False, index=True
    )
    installment_id: Mapped[str] = mapped_column(
        ForeignKey("subscription_installments.id"), nullable=False, index=True
    )
    user_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 8), nullable=False)
    currency: Mapped[str] = mapped_column(String(10), nullable=False, default="USDT")
    network: Mapped[str] = mapped_column(String(20), nullable=False, default="BSC")
    token_contract: Mapped[str] = mapped_column(String(100), nullable=False)
    receiving_address: Mapped[str] = mapped_column(String(100), nullable=False)
    transaction_hash: Mapped[str | None] = mapped_column(
        String(100), nullable=True, unique=True, index=True
    )
    payment_status: Mapped[str] = mapped_column(
        String(30), nullable=False, default="PENDING", index=True
    )
    block_number: Mapped[int | None] = mapped_column(BigInteger, nullable=True)
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class SubscriptionInvoice(Base, UUIDMixin):
    __tablename__ = "subscription_invoices"
    __table_args__ = (
        UniqueConstraint(
            "subscription_id", "installment_number", name="uq_invoice_subscription_part"
        ),
    )

    subscription_id: Mapped[str] = mapped_column(
        ForeignKey("user_subscriptions.id"), nullable=False, index=True
    )
    user_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    installment_number: Mapped[int] = mapped_column(Integer, nullable=False)
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 8), nullable=False)
    currency: Mapped[str] = mapped_column(String(10), nullable=False, default="USDT")
    invoice_status: Mapped[str] = mapped_column(
        String(30), nullable=False, default="PENDING", index=True
    )
    due_date: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, index=True)
    paid_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
