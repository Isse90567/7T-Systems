import logging

from temporalio import activity

from app.core.config import get_settings
from app.core.metrics import record_decision, track_activity
from app.features.exchanges.credentials import get_user_binance_client
from app.features.market_data.providers import to_strategy_candle
from app.features.market_data.service import get_snapshot
from app.features.trading.activities.serialization import deserialize_candles
from app.features.trading.repositories import save_decision
from app.features.trading.strategy.candles import validate_candles
from app.features.trading.strategy.decision import SetupInput, evaluate_setup
from app.features.trading.strategy.risk import CostEstimate
from app.features.trading.strategy.types import Candle
from app.infrastructure.binance.errors import ExchangeError
from app.infrastructure.cache.redis_cache import RedisCache
from app.shared.database.session import SessionLocal

logger = logging.getLogger(__name__)
TIMEFRAMES = ("4h", "1h", "15m", "5m")


def _load_cached_candles(
    cache: RedisCache, reference: str | None
) -> dict[str, list[Candle]] | None:
    if not reference:
        return None
    try:
        cached = cache.get(reference)
        if not isinstance(cached, dict):
            return None
        rows = cached.get("candles", cached)
        if not isinstance(rows, dict):
            return None
        candles: dict[str, list[Candle]] = {}
        for timeframe in TIMEFRAMES:
            values = rows.get(timeframe)
            if not values:
                return None
            parsed = values if isinstance(values[0], Candle) else deserialize_candles(values)
            candles[timeframe] = validate_candles(parsed, timeframe)
        return candles
    except Exception as exc:
        logger.warning(
            "Cached candles unusable",
            extra={"context": {"reference": reference, "error": type(exc).__name__}},
        )
        return None


def _load_snapshot_candles(session, symbol: str, settings) -> dict[str, list[Candle]]:
    snapshot = get_snapshot(session, symbol, settings)
    if not snapshot["data_ready"]:
        raise ExchangeError("Market data is incomplete.")
    candles: dict[str, list[Candle]] = {}
    for timeframe in TIMEFRAMES:
        rows = snapshot["candles"].get(timeframe) or []
        if not rows:
            raise ExchangeError(f"Cached {timeframe} candles are missing.")
        candles[timeframe] = validate_candles([to_strategy_candle(row) for row in rows], timeframe)
    return candles


@activity.defn
@track_activity("decide_trade")
async def decide_trade(payload: dict) -> dict:
    settings = get_settings()
    session = SessionLocal()
    try:
        cache = RedisCache(settings)
        candles = _load_cached_candles(cache, payload.get("candles_ref"))
        if candles is None:
            logger.warning(
                "Cached candles unavailable; loading from database",
                extra={
                    "context": {
                        "symbol": payload.get("symbol"),
                        "run_id": payload.get("run_id"),
                    }
                },
            )
            candles = _load_snapshot_candles(session, payload["symbol"], settings)

        exchange = get_user_binance_client(session, payload["user_id"])
        setup = SetupInput(
            symbol=payload["symbol"],
            candles_4h=candles["4h"],
            candles_1h=candles["1h"],
            candles_15m=candles["15m"],
            candles_5m=candles["5m"],
            ask=exchange.ask_price(payload["symbol"]),
            filters=exchange.exchange_info(payload["symbol"]),
            costs=CostEstimate(
                entry_fee=settings.binance_entry_fee,
                exit_fee=settings.binance_exit_fee,
                entry_slippage=settings.estimated_entry_slippage,
                exit_slippage=settings.estimated_exit_slippage,
            ),
            run_id=payload.get("run_id"),
            analysis=payload.get("analysis"),
            settings=settings,
        )
        decision = evaluate_setup(setup).as_dict()
        record_decision(decision["decision"])
        saved = save_decision(session, payload["run_id"], payload["user_id"], decision)
        decision["decision_id"] = saved.id
        decision["symbol"] = payload["symbol"]
        return decision
    finally:
        session.close()
