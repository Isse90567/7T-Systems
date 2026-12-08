from alembic import op

revision = "0001_initial"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    from app.shared.database.base import Base
    from app.shared.database.registry import MODELS  # noqa: F401

    Base.metadata.create_all(bind=op.get_bind())
    op.execute(
        """
        INSERT INTO trading_pairs (
            id, symbol, internal_asset_id, base_asset, quote_asset,
            provider_market_id, provider_symbol, supported_timeframes,
            trading_status, created_at
        )
        SELECT gen_random_uuid(), symbol, symbol, base, 'USDT', base, symbol,
               '["4h","1h","15m","5m"]'::jsonb, 'ACTIVE', now()
        FROM unnest(
            ARRAY['BTCUSDT','ETHUSDT','BNBUSDT','SOLUSDT','XRPUSDT',
                  'HYPEUSDT','LINKUSDT','LTCUSDT','TRXUSDT'],
            ARRAY['BTC','ETH','BNB','SOL','XRP','HYPE','LINK','LTC','TRX']
        ) AS pairs(symbol, base)
        ON CONFLICT (symbol) DO NOTHING
        """
    )


def downgrade() -> None:
    from app.shared.database.base import Base

    Base.metadata.drop_all(bind=op.get_bind())
