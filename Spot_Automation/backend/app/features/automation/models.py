from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.shared.database.base import Base, TimestampMixin, UUIDMixin


class AutomationInstance(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "automation_instances"

    user_id: Mapped[str] = mapped_column(String, nullable=False, unique=True, index=True)
    automation_status: Mapped[str] = mapped_column(String(20), nullable=False, default="STOPPED")
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    stopped_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    last_cycle_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    next_cycle_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    schedule_id: Mapped[str | None] = mapped_column(String(100), nullable=True)
    workflow_id: Mapped[str | None] = mapped_column(String(100), nullable=True)


class AutomationCycle(Base, UUIDMixin):
    __tablename__ = "automation_cycles"
    __table_args__ = (
        UniqueConstraint("workflow_id", "run_id", name="uq_automation_cycle_workflow_run"),
    )

    automation_id: Mapped[str] = mapped_column(
        ForeignKey("automation_instances.id"), nullable=False, index=True
    )
    cycle_number: Mapped[int] = mapped_column(Integer, nullable=False)
    cycle_status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="RUNNING", index=True
    )
    scheduled_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    started_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    error_details: Mapped[str | None] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    workflow_id: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    run_id: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)
    user_id: Mapped[str | None] = mapped_column(String(100), nullable=True, index=True)


class AutomationCyclePair(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "automation_cycle_pairs"
    __table_args__ = (UniqueConstraint("cycle_id", "symbol", name="uq_automation_cycle_pair"),)

    cycle_id: Mapped[str] = mapped_column(
        ForeignKey("automation_cycles.id"), nullable=False, index=True
    )
    symbol: Mapped[str] = mapped_column(String(20), nullable=False)
    pair_status: Mapped[str] = mapped_column(String(30), nullable=False)
    decision: Mapped[str | None] = mapped_column(String(20), nullable=True)
    signal_id: Mapped[str | None] = mapped_column(String(64), nullable=True)
    execution_result: Mapped[dict[str, Any] | None] = mapped_column(JSONB, nullable=True)
    error_details: Mapped[str | None] = mapped_column(Text, nullable=True)
