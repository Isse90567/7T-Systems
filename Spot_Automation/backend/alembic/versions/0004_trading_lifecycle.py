from alembic import op

revision = "0004_trading_lifecycle"
down_revision = "0003_market_data"
branch_labels = None
depends_on = None


DECISION_COLUMNS = (
    "decision_stage VARCHAR(20) DEFAULT 'FINAL'",
    "rank INTEGER",
    "strategy_signal_id VARCHAR(64)",
    "strategy_decision_id VARCHAR(64)",
    "approved_quantity NUMERIC(18, 8)",
    "allocated_capital NUMERIC(18, 8)",
    "risk_amount NUMERIC(18, 8)",
    "estimated_fees NUMERIC(18, 8)",
    "failed_conditions JSONB",
    "validation_results JSONB",
    "decision_inputs JSONB",
    "rule_version VARCHAR(40)",
)
EXECUTION_COLUMNS = (
    "client_order_id VARCHAR(36)",
    "remaining_quantity NUMERIC(18, 8) DEFAULT 0",
    "completed_at TIMESTAMP WITH TIME ZONE",
    "reconciliation_status VARCHAR(30) DEFAULT 'NONE'",
    "protection_status VARCHAR(30) DEFAULT 'PENDING'",
)
POSITION_COLUMNS = (
    "decision_id VARCHAR REFERENCES trading_decisions (id)",
    "strategy_reference VARCHAR(64)",
    "entry_fee NUMERIC(18, 8)",
    "exit_fee NUMERIC(18, 8)",
    "realized_pnl NUMERIC(18, 8)",
    "remaining_quantity NUMERIC(18, 8) DEFAULT 0",
    "protection_status VARCHAR(30) DEFAULT 'PENDING'",
    "protective_orders JSONB",
    "reconciliation_status VARCHAR(30) DEFAULT 'NONE'",
    "last_monitored_at TIMESTAMP WITH TIME ZONE",
)


def upgrade() -> None:
    for column in DECISION_COLUMNS:
        op.execute(f"ALTER TABLE trading_decisions ADD COLUMN IF NOT EXISTS {column}")
    for name in ("decision_stage", "strategy_signal_id", "strategy_decision_id"):
        op.execute(
            f"CREATE INDEX IF NOT EXISTS ix_trading_decisions_{name} "
            f"ON trading_decisions ({name})"
        )
    op.execute(
        "UPDATE trading_decisions SET decision_stage = 'FINAL' WHERE decision_stage IS NULL"
    )
    op.execute("ALTER TABLE trading_decisions ALTER COLUMN decision_stage SET NOT NULL")

    for column in EXECUTION_COLUMNS:
        op.execute(f"ALTER TABLE trade_executions ADD COLUMN IF NOT EXISTS {column}")
    op.execute(
        "UPDATE trade_executions SET remaining_quantity = 0 WHERE remaining_quantity IS NULL"
    )
    op.execute(
        "UPDATE trade_executions SET reconciliation_status = 'NONE' "
        "WHERE reconciliation_status IS NULL"
    )
    op.execute(
        "UPDATE trade_executions SET protection_status = 'PENDING' WHERE protection_status IS NULL"
    )
    op.execute("ALTER TABLE trade_executions ALTER COLUMN remaining_quantity SET NOT NULL")
    op.execute("ALTER TABLE trade_executions ALTER COLUMN reconciliation_status SET NOT NULL")
    op.execute("ALTER TABLE trade_executions ALTER COLUMN protection_status SET NOT NULL")
    op.execute(
        """
        DELETE FROM trade_executions
        WHERE id IN (
            SELECT id FROM (
                SELECT id, row_number() OVER (
                    PARTITION BY client_order_id ORDER BY created_at DESC, id DESC
                ) AS rn
                FROM trade_executions WHERE client_order_id IS NOT NULL
            ) ranked WHERE rn > 1
        )
        """
    )
    op.execute(
        "CREATE UNIQUE INDEX IF NOT EXISTS ix_trade_executions_client_order_id "
        "ON trade_executions (client_order_id)"
    )

    op.execute("ALTER TABLE trade_orders ADD COLUMN IF NOT EXISTS client_order_id VARCHAR(36)")
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_trade_orders_client_order_id "
        "ON trade_orders (client_order_id)"
    )

    for column in POSITION_COLUMNS:
        op.execute(f"ALTER TABLE open_positions ADD COLUMN IF NOT EXISTS {column}")
    op.execute(
        "UPDATE open_positions SET remaining_quantity = current_quantity "
        "WHERE remaining_quantity = 0 AND current_quantity > 0 AND position_status <> 'CLOSED'"
    )
    op.execute(
        "UPDATE open_positions SET protection_status = 'PENDING' WHERE protection_status IS NULL"
    )
    op.execute(
        "UPDATE open_positions SET reconciliation_status = 'NONE' "
        "WHERE reconciliation_status IS NULL"
    )
    op.execute("ALTER TABLE open_positions ALTER COLUMN remaining_quantity SET NOT NULL")
    op.execute("ALTER TABLE open_positions ALTER COLUMN protection_status SET NOT NULL")
    op.execute("ALTER TABLE open_positions ALTER COLUMN reconciliation_status SET NOT NULL")
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_open_positions_decision_id "
        "ON open_positions (decision_id)"
    )

    op.execute(
        """
        CREATE TABLE IF NOT EXISTS position_exits (
            id VARCHAR NOT NULL PRIMARY KEY,
            position_id VARCHAR NOT NULL REFERENCES open_positions (id),
            user_id VARCHAR NOT NULL,
            symbol VARCHAR(20) NOT NULL,
            side VARCHAR(10) NOT NULL DEFAULT 'SELL',
            quantity NUMERIC(18, 8) NOT NULL,
            average_price NUMERIC(18, 8),
            fee NUMERIC(18, 8),
            binance_order_id VARCHAR(64),
            client_order_id VARCHAR(36),
            realized_pnl NUMERIC(18, 8),
            status VARCHAR(30) NOT NULL DEFAULT 'PENDING',
            exit_timestamp TIMESTAMP WITH TIME ZONE,
            created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
            updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL
        )
        """
    )
    for name, column in (
        ("position_id", "position_id"),
        ("user_id", "user_id"),
        ("symbol", "symbol"),
        ("binance_order_id", "binance_order_id"),
        ("client_order_id", "client_order_id"),
    ):
        op.execute(
            f"CREATE INDEX IF NOT EXISTS ix_position_exits_{name} "
            f"ON position_exits ({column})"
        )


def downgrade() -> None:
    for name in ("client_order_id", "binance_order_id", "symbol", "user_id", "position_id"):
        op.execute(f"DROP INDEX IF EXISTS ix_position_exits_{name}")
    op.execute("DROP TABLE IF EXISTS position_exits")
    op.execute("DROP INDEX IF EXISTS ix_open_positions_decision_id")
    op.execute("DROP INDEX IF EXISTS ix_trade_orders_client_order_id")
    op.execute("DROP INDEX IF EXISTS ix_trade_executions_client_order_id")
    for column in (
        "last_monitored_at",
        "reconciliation_status",
        "protective_orders",
        "protection_status",
        "remaining_quantity",
        "realized_pnl",
        "exit_fee",
        "entry_fee",
        "strategy_reference",
        "decision_id",
    ):
        op.execute(f"ALTER TABLE open_positions DROP COLUMN IF EXISTS {column}")
    op.execute("ALTER TABLE trade_orders DROP COLUMN IF EXISTS client_order_id")
    for column in (
        "protection_status",
        "reconciliation_status",
        "completed_at",
        "remaining_quantity",
        "client_order_id",
    ):
        op.execute(f"ALTER TABLE trade_executions DROP COLUMN IF EXISTS {column}")
    for name in ("strategy_decision_id", "strategy_signal_id", "decision_stage"):
        op.execute(f"DROP INDEX IF EXISTS ix_trading_decisions_{name}")
    for column in reversed(DECISION_COLUMNS):
        op.execute(f"ALTER TABLE trading_decisions DROP COLUMN IF EXISTS {column.split()[0]}")
