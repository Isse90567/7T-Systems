from alembic import op

revision = "0003_market_data"
down_revision = "0002_trading_reliability"
branch_labels = None
depends_on = None


PAIRS = (
    ("BTCUSDT", "BTC"),
    ("ETHUSDT", "ETH"),
    ("BNBUSDT", "BNB"),
    ("SOLUSDT", "SOL"),
    ("XRPUSDT", "XRP"),
    ("HYPEUSDT", "HYPE"),
    ("LINKUSDT", "LINK"),
    ("LTCUSDT", "LTC"),
    ("TRXUSDT", "TRX"),
)


def upgrade() -> None:
    for column in (
        "internal_asset_id VARCHAR(20)",
        "provider_market_id VARCHAR(80)",
        "provider_symbol VARCHAR(40)",
        "supported_timeframes JSONB",
    ):
        op.execute(f"ALTER TABLE trading_pairs ADD COLUMN IF NOT EXISTS {column}")
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_trading_pairs_trading_status "
        "ON trading_pairs (trading_status)"
    )
    op.execute("UPDATE trading_pairs SET internal_asset_id = symbol WHERE internal_asset_id IS NULL")
    op.execute(
        "UPDATE trading_pairs SET provider_market_id = substring(symbol from 1 for length(symbol)-4) "
        "WHERE provider_market_id IS NULL"
    )
    op.execute("UPDATE trading_pairs SET provider_symbol = symbol WHERE provider_symbol IS NULL")
    op.execute(
        "UPDATE trading_pairs SET supported_timeframes = '[\"4h\",\"1h\",\"15m\",\"5m\"]'::jsonb "
        "WHERE supported_timeframes IS NULL"
    )
    op.execute("ALTER TABLE trading_pairs ALTER COLUMN internal_asset_id SET NOT NULL")
    for symbol, base in PAIRS:
        op.execute(
            """
            INSERT INTO trading_pairs (
                id, symbol, internal_asset_id, base_asset, quote_asset,
                provider_market_id, provider_symbol, supported_timeframes,
                trading_status, created_at
            )
            SELECT gen_random_uuid(), '{symbol}', '{symbol}', '{base}', 'USDT', '{base}', '{symbol}',
                   '["4h","1h","15m","5m"]'::jsonb, 'ACTIVE', now()
            WHERE NOT EXISTS (SELECT 1 FROM trading_pairs WHERE symbol = '{symbol}')
            """
        )

    op.execute(
        """
        CREATE TABLE IF NOT EXISTS market_candles (
            id VARCHAR NOT NULL PRIMARY KEY,
            trading_pair_id VARCHAR NOT NULL REFERENCES trading_pairs (id),
            timeframe VARCHAR(10) NOT NULL,
            open_time TIMESTAMP WITH TIME ZONE NOT NULL,
            close_time TIMESTAMP WITH TIME ZONE NOT NULL,
            open NUMERIC(24, 12) NOT NULL,
            high NUMERIC(24, 12) NOT NULL,
            low NUMERIC(24, 12) NOT NULL,
            close NUMERIC(24, 12) NOT NULL,
            volume NUMERIC(24, 12) NOT NULL,
            provider VARCHAR(40) NOT NULL,
            provider_market_id VARCHAR(80) NOT NULL,
            retrieved_at TIMESTAMP WITH TIME ZONE NOT NULL,
            is_closed BOOLEAN NOT NULL DEFAULT TRUE,
            validation_status VARCHAR(30) NOT NULL DEFAULT 'VALID',
            created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
            updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
            CONSTRAINT uq_market_candle_identity UNIQUE (trading_pair_id, timeframe, open_time)
        )
        """
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_market_candles_trading_pair_id "
        "ON market_candles (trading_pair_id)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_market_candles_timeframe "
        "ON market_candles (timeframe)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_market_candle_lookup "
        "ON market_candles (trading_pair_id, timeframe, open_time)"
    )
    op.execute(
        """
        CREATE TABLE IF NOT EXISTS pair_timeframe_status (
            id VARCHAR NOT NULL PRIMARY KEY,
            trading_pair_id VARCHAR NOT NULL REFERENCES trading_pairs (id),
            timeframe VARCHAR(10) NOT NULL,
            status VARCHAR(30) NOT NULL DEFAULT 'INITIALIZING',
            latest_open_time TIMESTAMP WITH TIME ZONE,
            latest_close_time TIMESTAMP WITH TIME ZONE,
            candle_count INTEGER NOT NULL DEFAULT 0,
            last_error VARCHAR(1000),
            last_sync_at TIMESTAMP WITH TIME ZONE,
            created_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
            updated_at TIMESTAMP WITH TIME ZONE DEFAULT now() NOT NULL,
            CONSTRAINT uq_pair_timeframe_status UNIQUE (trading_pair_id, timeframe)
        )
        """
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_pair_timeframe_status_trading_pair_id "
        "ON pair_timeframe_status (trading_pair_id)"
    )
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_pair_timeframe_status_timeframe "
        "ON pair_timeframe_status (timeframe)"
    )

    for column in (
        "resistance_zones JSONB",
        "analysis_score JSONB",
        "data_quality_status VARCHAR(30)",
    ):
        op.execute(f"ALTER TABLE market_analysis_results ADD COLUMN IF NOT EXISTS {column}")
    op.execute(
        "CREATE INDEX IF NOT EXISTS ix_market_analysis_results_data_quality_status "
        "ON market_analysis_results (data_quality_status)"
    )


def downgrade() -> None:
    op.execute(
        "DROP INDEX IF EXISTS ix_market_analysis_results_data_quality_status"
    )
    for column in ("data_quality_status", "analysis_score", "resistance_zones"):
        op.execute(f"ALTER TABLE market_analysis_results DROP COLUMN IF EXISTS {column}")
    for table in ("pair_timeframe_status", "market_candles"):
        op.execute(f"DROP TABLE IF EXISTS {table}")
    op.execute("DROP INDEX IF EXISTS ix_trading_pairs_trading_status")
    for column in ("supported_timeframes", "provider_symbol", "provider_market_id", "internal_asset_id"):
        op.execute(f"ALTER TABLE trading_pairs DROP COLUMN IF EXISTS {column}")
