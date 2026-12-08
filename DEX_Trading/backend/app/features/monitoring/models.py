from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Index, Numeric, String, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column

from app.shared.database.base import Base, UUIDMixin


class BlockchainVerification(Base, UUIDMixin):
    __tablename__ = "blockchain_verifications"
    __table_args__ = (
        UniqueConstraint("execution_id", name="uq_blockchain_verifications_execution"),
        UniqueConstraint("transaction_signature", name="uq_blockchain_verifications_signature"),
        Index("ix_blockchain_verifications_execution", "execution_id"),
        Index("ix_blockchain_verifications_status", "verification_status"),
        Index("ix_blockchain_verifications_verified_at", "verified_at"),
    )

    execution_id: Mapped[str] = mapped_column(ForeignKey("trade_executions.id"), nullable=False)
    transaction_signature: Mapped[str] = mapped_column(String(200), nullable=False)
    wallet_address: Mapped[str] = mapped_column(String(80), nullable=False)
    token_address: Mapped[str] = mapped_column(String(80), nullable=False)
    verification_status: Mapped[str] = mapped_column(String(20), nullable=False, default="PENDING")
    actual_sol_spent: Mapped[Decimal | None] = mapped_column(Numeric(20, 9), nullable=True)
    actual_token_received: Mapped[Decimal | None] = mapped_column(Numeric(38, 18), nullable=True)
    transaction_fee: Mapped[Decimal | None] = mapped_column(Numeric(20, 9), nullable=True)
    block_slot: Mapped[int | None] = mapped_column(nullable=True)
    block_time: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
