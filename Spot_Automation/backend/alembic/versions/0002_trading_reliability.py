from alembic import op

revision = "0002_trading_reliability"
down_revision = "0001_initial"
branch_labels = None
depends_on = None


def _add_unique(name: str, table: str, columns: str) -> None:
    op.execute(
        f"""
        DO $$
        BEGIN
            IF NOT EXISTS (
                SELECT 1 FROM pg_constraint
                WHERE conname = '{name}' AND conrelid = '{table}'::regclass
            ) THEN
                ALTER TABLE {table} ADD CONSTRAINT {name} UNIQUE ({columns});
            END IF;
        END $$;
        """
    )


def upgrade() -> None:
    op.execute(
        "ALTER TABLE market_analysis_results "
        "ADD COLUMN IF NOT EXISTS decision_inputs JSONB"
    )
    op.execute(
        """
        DELETE FROM market_analysis_results
        WHERE id IN (
            SELECT id FROM (
                SELECT id, row_number() OVER (
                    PARTITION BY workflow_run_id, symbol, timeframe
                    ORDER BY analysis_timestamp DESC, id DESC
                ) AS rn
                FROM market_analysis_results
            ) ranked WHERE rn > 1
        )
        """
    )
    _add_unique(
        "uq_market_analysis_run_symbol_timeframe",
        "market_analysis_results",
        "workflow_run_id, symbol, timeframe",
    )

    op.execute(
        """
        DELETE FROM trade_orders
        WHERE id IN (
            SELECT id FROM (
                SELECT id, row_number() OVER (
                    PARTITION BY execution_id ORDER BY created_at DESC, id DESC
                ) AS rn
                FROM trade_orders
            ) ranked WHERE rn > 1
        )
        """
    )
    _add_unique("uq_trade_order_execution", "trade_orders", "execution_id")

    op.execute(
        """
        DELETE FROM open_positions
        WHERE id IN (
            SELECT id FROM (
                SELECT id, row_number() OVER (
                    PARTITION BY execution_id ORDER BY opened_at DESC, created_at DESC, id DESC
                ) AS rn
                FROM open_positions
            ) ranked WHERE rn > 1
        )
        """
    )
    _add_unique("uq_open_position_execution", "open_positions", "execution_id")

    op.execute(
        "ALTER TABLE automation_instances "
        "ADD COLUMN IF NOT EXISTS workflow_id VARCHAR(100)"
    )
    for column in ("workflow_id", "run_id", "user_id"):
        op.execute(
            f"ALTER TABLE automation_cycles ADD COLUMN IF NOT EXISTS {column} VARCHAR(100)"
        )
        op.execute(
            f"CREATE INDEX IF NOT EXISTS ix_automation_cycles_{column} "
            f"ON automation_cycles ({column})"
        )
    _add_unique(
        "uq_automation_cycle_workflow_run",
        "automation_cycles",
        "workflow_id, run_id",
    )

    op.execute(
        """
        CREATE TABLE IF NOT EXISTS automation_cycle_pairs (
            id VARCHAR NOT NULL PRIMARY KEY,
            cycle_id VARCHAR NOT NULL REFERENCES automation_cycles (id),
            symbol VARCHAR(20) NOT NULL,
            pair_status VARCHAR(30) NOT NULL,
            decision VARCHAR(20),
            signal_id VARCHAR(64),
            execution_result JSONB,
            error_details TEXT,
            created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
            updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
            CONSTRAINT uq_automation_cycle_pair UNIQUE (cycle_id, symbol)
        )
        """
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_automation_cycle_pairs_cycle_id "
        "ON automation_cycle_pairs (cycle_id)"
    )


def downgrade() -> None:
    op.execute("DROP INDEX IF EXISTS ix_automation_cycle_pairs_cycle_id")
    op.execute("DROP TABLE IF EXISTS automation_cycle_pairs")
    op.execute(
        "ALTER TABLE automation_cycles "
        "DROP CONSTRAINT IF EXISTS uq_automation_cycle_workflow_run"
    )
    for column in ("user_id", "run_id", "workflow_id"):
        op.execute(f"DROP INDEX IF EXISTS ix_automation_cycles_{column}")
        op.execute(f"ALTER TABLE automation_cycles DROP COLUMN IF EXISTS {column}")
    op.execute("ALTER TABLE automation_instances DROP COLUMN IF EXISTS workflow_id")
    op.execute(
        "ALTER TABLE open_positions "
        "DROP CONSTRAINT IF EXISTS uq_open_position_execution"
    )
    op.execute("ALTER TABLE trade_orders DROP CONSTRAINT IF EXISTS uq_trade_order_execution")
    op.execute(
        "ALTER TABLE market_analysis_results "
        "DROP CONSTRAINT IF EXISTS uq_market_analysis_run_symbol_timeframe"
    )
    op.execute(
        "ALTER TABLE market_analysis_results DROP COLUMN IF EXISTS decision_inputs"
    )
