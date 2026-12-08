from datetime import datetime
from decimal import Decimal

from sqlalchemy import DateTime, ForeignKey, Index, Numeric, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from app.shared.database.base import Base, TimestampMixin, UUIDMixin


class MarketCandleRecord(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "market_candles"
    __table_args__ = (
        UniqueConstraint(
            "trading_pair_id", "timeframe", "open_time", name="uq_market_candle_identity"
        ),
        Index("ix_market_candle_lookup", "trading_pair_id", "timeframe", "open_time"),
    )

    trading_pair_id: Mapped[str] = mapped_column(
        ForeignKey("trading_pairs.id"), nullable=False, index=True
    )
    timeframe: Mapped[str] = mapped_column(String(10), nullable=False)
    open_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    close_time: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    open: Mapped[Decimal] = mapped_column(Numeric(24, 12), nullable=False)
    high: Mapped[Decimal] = mapped_column(Numeric(24, 12), nullable=False)
    low: Mapped[Decimal] = mapped_column(Numeric(24, 12), nullable=False)
    close: Mapped[Decimal] = mapped_column(Numeric(24, 12), nullable=False)
    volume: Mapped[Decimal] = mapped_column(Numeric(24, 12), nullable=False)
    provider: Mapped[str] = mapped_column(String(40), nullable=False)
    provider_market_id: Mapped[str] = mapped_column(String(80), nullable=False)
    retrieved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    is_closed: Mapped[bool] = mapped_column(default=True, nullable=False)
    validation_status: Mapped[str] = mapped_column(String(30), nullable=False, default="VALID")


class PairTimeframeStatus(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "pair_timeframe_status"
    __table_args__ = (
        UniqueConstraint("trading_pair_id", "timeframe", name="uq_pair_timeframe_status"),
    )

    trading_pair_id: Mapped[str] = mapped_column(
        ForeignKey("trading_pairs.id"), nullable=False, index=True
    )
    timeframe: Mapped[str] = mapped_column(String(10), nullable=False, index=True)
    status: Mapped[str] = mapped_column(String(30), nullable=False, default="INITIALIZING")
    latest_open_time: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    latest_close_time: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    candle_count: Mapped[int] = mapped_column(default=0, nullable=False)
    last_error: Mapped[str | None] = mapped_column(String(1000), nullable=True)
    last_sync_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
