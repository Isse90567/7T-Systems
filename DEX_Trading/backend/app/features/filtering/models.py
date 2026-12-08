from datetime import datetime
from typing import Any

from sqlalchemy import DateTime, ForeignKey, Index, String, Text, func
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.shared.database.base import Base, UUIDMixin


class TokenEvaluation(Base, UUIDMixin):
    __tablename__ = "token_evaluations"
    __table_args__ = (
        Index("ix_token_evaluations_chain_token", "chain_id", "token_address"),
        Index("ix_token_evaluations_decision", "decision"),
        Index("ix_token_evaluations_evaluated_at", "evaluated_at"),
    )

    chain_id: Mapped[str] = mapped_column(String(20), nullable=False)
    token_address: Mapped[str] = mapped_column(String(80), nullable=False)
    token_symbol: Mapped[str] = mapped_column(String(40), nullable=False, default="")
    token_name: Mapped[str] = mapped_column(String(160), nullable=False, default="")
    rule_version: Mapped[str] = mapped_column(String(40), nullable=False)
    discovery_event_id: Mapped[str] = mapped_column(String(160), nullable=False, index=True)
    decision: Mapped[str] = mapped_column(String(20), nullable=False)
    evaluated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    summary: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    findings: Mapped[list["TokenEvaluationFinding"]] = relationship(
        back_populates="evaluation", cascade="all, delete-orphan", lazy="selectin"
    )


class TokenEvaluationFinding(Base, UUIDMixin):
    __tablename__ = "token_evaluation_findings"
    __table_args__ = (
        Index("ix_token_evaluation_findings_evaluation", "evaluation_id"),
        Index("ix_token_evaluation_findings_rule", "rule_code"),
        Index("ix_token_evaluation_findings_result", "result"),
    )

    evaluation_id: Mapped[str] = mapped_column(
        ForeignKey("token_evaluations.id", ondelete="CASCADE"), nullable=False
    )
    rule_code: Mapped[str] = mapped_column(String(80), nullable=False)
    category: Mapped[str] = mapped_column(String(20), nullable=False)
    result: Mapped[str] = mapped_column(String(20), nullable=False)
    severity: Mapped[str] = mapped_column(String(20), nullable=False)
    observed_value: Mapped[Any | None] = mapped_column(JSONB, nullable=True)
    expected_value: Mapped[Any | None] = mapped_column(JSONB, nullable=True)
    reason: Mapped[str] = mapped_column(Text, nullable=False, default="")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    evaluation: Mapped[TokenEvaluation] = relationship(back_populates="findings")
