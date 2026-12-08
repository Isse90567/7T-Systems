"""initial dex trading schema

Revision ID: 0001
Revises:
Create Date: 2026-12-05
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "0001"
down_revision: str | None = None
branch_labels: Sequence[str] | None = None
depends_on: Sequence[str] | None = None


def upgrade() -> None:
    op.create_table(
        "token_evaluations",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("chain_id", sa.String(20), nullable=False),
        sa.Column("token_address", sa.String(80), nullable=False),
        sa.Column("token_symbol", sa.String(40), nullable=False),
        sa.Column("token_name", sa.String(160), nullable=False),
        sa.Column("rule_version", sa.String(40), nullable=False),
        sa.Column("discovery_event_id", sa.String(160), nullable=False),
        sa.Column("decision", sa.String(20), nullable=False),
        sa.Column("evaluated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("expires_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("summary", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_token_evaluations_chain_token", "token_evaluations", ["chain_id", "token_address"])
    op.create_index("ix_token_evaluations_decision", "token_evaluations", ["decision"])
    op.create_index("ix_token_evaluations_evaluated_at", "token_evaluations", ["evaluated_at"])
    op.create_index("ix_token_evaluations_discovery_event_id", "token_evaluations", ["discovery_event_id"])

    op.create_table(
        "token_evaluation_findings",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "evaluation_id",
            sa.String(36),
            sa.ForeignKey("token_evaluations.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("rule_code", sa.String(80), nullable=False),
        sa.Column("category", sa.String(20), nullable=False),
        sa.Column("result", sa.String(20), nullable=False),
        sa.Column("severity", sa.String(20), nullable=False),
        sa.Column("observed_value", postgresql.JSONB(), nullable=True),
        sa.Column("expected_value", postgresql.JSONB(), nullable=True),
        sa.Column("reason", sa.Text(), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index("ix_token_evaluation_findings_evaluation", "token_evaluation_findings", ["evaluation_id"])
    op.create_index("ix_token_evaluation_findings_rule", "token_evaluation_findings", ["rule_code"])
    op.create_index("ix_token_evaluation_findings_result", "token_evaluation_findings", ["result"])

    op.create_table(
        "user_trading_accounts",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(100), nullable=False),
        sa.Column("wallet_address", sa.String(80), nullable=False),
        sa.Column("wallet_network", sa.String(20), nullable=False),
        sa.Column("wallet_status", sa.String(20), nullable=False),
        sa.Column("auto_trading_enabled", sa.Boolean(), nullable=False),
        sa.Column("connected_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("disconnected_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("user_id", name="uq_user_trading_accounts_user"),
    )
    op.create_index("ix_user_trading_accounts_wallet", "user_trading_accounts", ["wallet_address"])
    op.create_index("ix_user_trading_accounts_status", "user_trading_accounts", ["wallet_status"])

    op.create_table(
        "trade_executions",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("user_id", sa.String(100), nullable=False),
        sa.Column("token_address", sa.String(80), nullable=False),
        sa.Column("token_symbol", sa.String(40), nullable=False),
        sa.Column("token_name", sa.String(160), nullable=False),
        sa.Column("wallet_address", sa.String(80), nullable=False),
        sa.Column("chain_id", sa.String(20), nullable=False),
        sa.Column("buy_amount_sol", sa.Numeric(20, 9), nullable=False),
        sa.Column("actual_sol_spent", sa.Numeric(20, 9), nullable=True),
        sa.Column("actual_token_received", sa.Numeric(38, 18), nullable=True),
        sa.Column("execution_price", sa.Numeric(38, 18), nullable=True),
        sa.Column("slippage", sa.Numeric(20, 9), nullable=True),
        sa.Column("status", sa.String(24), nullable=False),
        sa.Column("failure_reason", sa.Text(), nullable=True),
        sa.Column("discovery_event_id", sa.String(160), nullable=False),
        sa.Column("evaluation_id", sa.String(36), sa.ForeignKey("token_evaluations.id"), nullable=True),
        sa.Column("idempotency_key", sa.String(200), nullable=False),
        sa.Column("quote_id", sa.String(120), nullable=True),
        sa.Column("expected_token_amount", sa.Numeric(38, 18), nullable=True),
        sa.Column("price_impact_percent", sa.Numeric(12, 4), nullable=True),
        sa.Column("approval_expires_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("started_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("completed_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("idempotency_key", name="uq_trade_executions_idempotency"),
    )
    op.create_index("ix_trade_executions_user", "trade_executions", ["user_id"])
    op.create_index("ix_trade_executions_token", "trade_executions", ["token_address"])
    op.create_index("ix_trade_executions_status", "trade_executions", ["status"])
    op.create_index("ix_trade_executions_created", "trade_executions", ["created_at"])
    op.create_index("ix_trade_executions_discovery_event_id", "trade_executions", ["discovery_event_id"])
    op.create_index("ix_trade_executions_evaluation_id", "trade_executions", ["evaluation_id"])

    op.create_table(
        "execution_attempts",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column(
            "execution_id",
            sa.String(36),
            sa.ForeignKey("trade_executions.id", ondelete="CASCADE"),
            nullable=False,
        ),
        sa.Column("attempt_number", sa.Integer(), nullable=False),
        sa.Column("transaction_signature", sa.String(200), nullable=True),
        sa.Column("status", sa.String(20), nullable=False),
        sa.Column("error_message", sa.Text(), nullable=True),
        sa.Column("blockhash", sa.String(120), nullable=True),
        sa.Column("quote_id", sa.String(120), nullable=True),
        sa.Column("prepared_transaction", postgresql.JSONB(), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("broadcasted_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("confirmed_at", sa.DateTime(timezone=True), nullable=True),
        sa.UniqueConstraint("execution_id", "attempt_number", name="uq_execution_attempts_number"),
        sa.UniqueConstraint("transaction_signature", name="uq_execution_attempts_signature"),
    )
    op.create_index("ix_execution_attempts_execution", "execution_attempts", ["execution_id"])
    op.create_index("ix_execution_attempts_status", "execution_attempts", ["status"])

    op.create_table(
        "blockchain_verifications",
        sa.Column("id", sa.String(36), primary_key=True),
        sa.Column("execution_id", sa.String(36), sa.ForeignKey("trade_executions.id"), nullable=False),
        sa.Column("transaction_signature", sa.String(200), nullable=False),
        sa.Column("wallet_address", sa.String(80), nullable=False),
        sa.Column("token_address", sa.String(80), nullable=False),
        sa.Column("verification_status", sa.String(20), nullable=False),
        sa.Column("actual_sol_spent", sa.Numeric(20, 9), nullable=True),
        sa.Column("actual_token_received", sa.Numeric(38, 18), nullable=True),
        sa.Column("transaction_fee", sa.Numeric(20, 9), nullable=True),
        sa.Column("block_slot", sa.BigInteger(), nullable=True),
        sa.Column("block_time", sa.DateTime(timezone=True), nullable=True),
        sa.Column("verified_at", sa.DateTime(timezone=True), nullable=True),
        sa.Column("created_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.UniqueConstraint("execution_id", name="uq_blockchain_verifications_execution"),
        sa.UniqueConstraint("transaction_signature", name="uq_blockchain_verifications_signature"),
    )
    op.create_index("ix_blockchain_verifications_execution", "blockchain_verifications", ["execution_id"])
    op.create_index("ix_blockchain_verifications_status", "blockchain_verifications", ["verification_status"])
    op.create_index("ix_blockchain_verifications_verified_at", "blockchain_verifications", ["verified_at"])


def downgrade() -> None:
    op.drop_table("blockchain_verifications")
    op.drop_table("execution_attempts")
    op.drop_table("trade_executions")
    op.drop_table("user_trading_accounts")
    op.drop_table("token_evaluation_findings")
    op.drop_table("token_evaluations")
