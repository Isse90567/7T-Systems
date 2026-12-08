from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Integer, JSON, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.shared.database.base import Base, TimestampMixin, UUIDMixin


class CorePayment(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "payment"
    __table_args__ = (
        UniqueConstraint("idempotency_key", name="uq_payment_idempotency_key"),
        UniqueConstraint("webhook_event_id", name="uq_payment_webhook_event_id"),
    )

    user_id: Mapped[str] = mapped_column(String(64), nullable=False, index=True)
    product_id: Mapped[str] = mapped_column(ForeignKey("product_catalog.id"), nullable=False, index=True)
    subscription_id: Mapped[str | None] = mapped_column(ForeignKey("subscription.id"), nullable=True, index=True)
    provider: Mapped[str] = mapped_column(String(40), nullable=False, index=True)
    provider_ref: Mapped[str | None] = mapped_column(String(160), nullable=True, index=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(160), nullable=True)
    webhook_event_id: Mapped[str | None] = mapped_column(String(160), nullable=True)
    amount: Mapped[Decimal] = mapped_column(Numeric(18, 8), nullable=False)
    currency: Mapped[str] = mapped_column(String(10), nullable=False, default="USDT")
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="PENDING", index=True)
    kind: Mapped[str] = mapped_column(String(30), nullable=False, default="PAYMENT")
    installment_number: Mapped[int | None] = mapped_column(Integer, nullable=True)
    verification: Mapped[dict] = mapped_column(JSON, nullable=False, default=dict)
    confirmed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    metadata_json: Mapped[dict] = mapped_column("metadata", JSON, nullable=False, default=dict)
