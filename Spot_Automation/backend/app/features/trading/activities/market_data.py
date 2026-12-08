import logging

from temporalio import activity

from app.core.config import get_settings
from app.core.metrics import track_activity
from app.features.market_data.providers import build_provider, to_strategy_candle
from app.features.market_data.service import get_snapshot, sync_pair
from app.features.trading.activities.serialization import serialize_candles
from app.features.trading.repositories import create_workflow_run
from app.infrastructure.cache.redis_cache import RedisCache
from app.shared.database.session import SessionLocal

logger = logging.getLogger(__name__)


@activity.defn
@track_activity("fetch_market_data")
async def fetch_market_data(payload: dict) -> dict:
    settings = get_settings()
    session = SessionLocal()
    try:
        create_workflow_run(session, payload["user_id"], payload["symbol"], payload["run_id"])
        provider = build_provider(settings.market_data_provider)
        sync = sync_pair(
            session,
            payload["symbol"],
            settings,
            provider=provider,
        )
        if not sync.data_ready:
            return {
                "symbol": payload["symbol"],
                "data_ready": False,
                "statuses": sync.timeframes,
                "error": "Market data is incomplete.",
            }

        snapshot = get_snapshot(session, payload["symbol"], settings)
        payload_candles = {
            timeframe: serialize_candles([to_strategy_candle(candle) for candle in rows])
            for timeframe, rows in snapshot["candles"].items()
        }
        cache = RedisCache(settings)
        run_key = cache.key("ohlcv_run", payload["run_id"], payload["symbol"])
        cached = cache.set(run_key, {"candles": payload_candles}, "ohlcv_run")
        if not cached:
            logger.warning(
                "OHLCV handoff cache write failed; decisions will read from the database",
                extra={"context": {"run_id": payload["run_id"], "symbol": payload["symbol"]}},
            )
        return {
            "symbol": payload["symbol"],
            "data_ready": True,
            "statuses": sync.timeframes,
            "candles_ref": run_key if cached else None,
            "snapshot": {
                "data_status": snapshot["data_status"],
                "candle_details": snapshot["candle_details"],
            },
        }
    finally:
        session.close()
