import asyncio
import json
import logging
import uuid
from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any

from redis.asyncio import Redis
from redis.exceptions import RedisError

from app.core.config import Settings, get_settings
from app.core.metrics import DISCOVERY_ERRORS, DISCOVERY_EVENTS, EVALUATIONS
from app.core.redis import create_redis
from app.features.filtering import repositories as filtering_repo
from app.features.filtering.services import evaluate_and_store
from app.features.trading import repositories as trading_repo
from app.infrastructure.binance_alpha.client import (
    BinanceAlphaClient,
    is_solana_candidate,
    normalize_token,
)
from app.infrastructure.temporal.client import start_workflow
from app.shared.database.session import SessionLocal

logger = logging.getLogger(__name__)


def _dedup_key(prefix: str, address: str) -> str:
    return f"{prefix}discovered:{address}"


async def _claim_token(redis: Redis, settings: Settings, token: dict[str, Any]) -> bool:
    try:
        claimed = await redis.set(
            _dedup_key(settings.redis_key_prefix, token["address"]),
            "1",
            nx=True,
            ex=settings.discovery_dedup_ttl_seconds,
        )
        return bool(claimed)
    except RedisError as exc:
        DISCOVERY_ERRORS.labels("redis_dedup").inc()
        logger.warning(
            "Redis dedup unavailable (%s); checking database",
            type(exc).__name__,
        )
        try:
            since = datetime.now(UTC) - timedelta(seconds=settings.discovery_dedup_ttl_seconds)
            with SessionLocal() as db:
                recent = filtering_repo.evaluated_since(
                    db, token["chain_id"], token["address"], since
                )
            return not recent
        except Exception as db_exc:
            logger.warning(
                "Database dedup check failed (%s); skipping token",
                type(db_exc).__name__,
            )
            return False


async def _release_token(redis: Redis, settings: Settings, address: str) -> None:
    try:
        await redis.delete(_dedup_key(settings.redis_key_prefix, address))
    except RedisError as exc:
        logger.warning("Redis dedup release failed (%s)", type(exc).__name__)


async def publish(redis: Redis, event: dict[str, Any]) -> None:
    try:
        await redis.publish(
            get_settings().redis_key_prefix + "events", json.dumps(event, default=str)
        )
    except (RedisError, TypeError, ValueError) as exc:
        DISCOVERY_ERRORS.labels("redis_publish").inc()
        logger.warning("Redis publish failed (%s)", type(exc).__name__)


async def run_discovery_cycle(redis: Redis) -> dict[str, int]:
    settings = get_settings()
    client = BinanceAlphaClient()
    try:
        raw_tokens = await client.token_list()
    except Exception as exc:
        DISCOVERY_ERRORS.labels("token_list").inc()
        logger.warning("Alpha token list failed: %s", exc)
        return {"candidates": 0, "evaluated": 0, "executions": 0}
    candidates = [normalize_token(item) for item in raw_tokens]
    candidates = [item for item in candidates if is_solana_candidate(item)]
    candidates.sort(key=lambda item: (item["volume_24h"], item["liquidity"]), reverse=True)
    executed = 0
    evaluated = 0
    semaphore = asyncio.Semaphore(settings.max_parallel_evaluations)
    new_items: list[dict[str, Any]] = []
    for token in candidates:
        if len(new_items) >= settings.max_new_tokens_per_cycle:
            break
        if not await _claim_token(redis, settings, token):
            continue
        new_items.append(token)

    async def process(token: dict[str, Any]) -> tuple[dict[str, Any], int]:
        async with semaphore:
            event_id = f"{token['address']}:{uuid.uuid4().hex[:12]}"
            try:
                result = await evaluate_and_store(token, event_id)
            except Exception as exc:
                DISCOVERY_ERRORS.labels("evaluate").inc()
                logger.warning("Evaluation failed for %s: %s", token["address"], exc)
                await _release_token(redis, settings, token["address"])
                return {"decision": "ERROR"}, 0
            EVALUATIONS.labels(result["decision"]).inc()
            if result["decision"] != "QUALIFIED":
                return result, 0
            created = 0
            with SessionLocal() as db:
                accounts = trading_repo.enabled_accounts(db)
                for account in accounts:
                    execution, is_new = trading_repo.create_execution(
                        db,
                        {
                            "user_id": account.user_id,
                            "token_address": token["address"],
                            "token_symbol": token["symbol"],
                            "token_name": token["name"],
                            "wallet_address": account.wallet_address,
                            "chain_id": token["chain_id"],
                            "buy_amount_sol": Decimal(str(settings.buy_amount_sol)),
                            "status": "PENDING",
                            "discovery_event_id": event_id,
                            "evaluation_id": result["evaluation_id"],
                            "idempotency_key": f"{event_id}:{account.user_id}",
                        },
                    )
                    if not is_new:
                        continue
                    created += 1
                    await publish(
                        redis,
                        {
                            "type": "execution.created",
                            "data": {
                                "execution_id": execution.id,
                                "user_id": execution.user_id,
                                "token_symbol": execution.token_symbol,
                                "status": execution.status,
                            },
                            "at": datetime.now(UTC).isoformat(),
                        },
                    )
                    try:
                        await start_workflow(
                            "TradeExecutionWorkflow",
                            execution.id,
                            f"dex-trade-{execution.id}",
                        )
                    except Exception as exc:
                        DISCOVERY_ERRORS.labels("start_trade_workflow").inc()
                        logger.warning("Could not start trade workflow: %s", exc)
                        trading_repo.update_execution(
                            db,
                            execution,
                            {"status": "AWAITING_APPROVAL", "failure_reason": None},
                        )
                await publish(
                    redis,
                    {
                        "type": "evaluation.completed",
                        "data": {
                            "evaluation_id": result["evaluation_id"],
                            "decision": result["decision"],
                            "token_address": token["address"],
                            "token_symbol": token["symbol"],
                        },
                        "at": datetime.now(UTC).isoformat(),
                    },
                )
            return result, created

    outcomes = await asyncio.gather(*(process(token) for token in new_items))
    evaluated = sum(1 for result, _ in outcomes if result.get("decision") != "ERROR")
    executed = sum(created for _, created in outcomes)
    if new_items:
        DISCOVERY_EVENTS.labels("alpha").inc(len(new_items))
    return {"candidates": len(candidates), "evaluated": evaluated, "executions": executed}


async def websocket_listener(stop_event: asyncio.Event, refresh: asyncio.Event) -> None:
    import websockets

    settings = get_settings()
    while not stop_event.is_set():
        try:
            async with websockets.connect(settings.binance_alpha_ws_url, ping_interval=20) as ws:
                await ws.send(
                    json.dumps(
                        {"method": "SUBSCRIBE", "params": settings.alpha_ws_streams_list, "id": 1}
                    )
                )
                async for _ in ws:
                    if stop_event.is_set():
                        return
                    refresh.set()
        except Exception as exc:
            DISCOVERY_ERRORS.labels("websocket").inc()
            logger.warning("Alpha websocket disconnected: %s", exc)
            try:
                await asyncio.wait_for(stop_event.wait(), timeout=10)
            except TimeoutError:
                pass


async def discovery_loop(stop_event: asyncio.Event) -> None:
    settings = get_settings()
    redis = create_redis()
    refresh = asyncio.Event()
    ws_task = None
    if settings.discovery_ws_enabled:
        ws_task = asyncio.create_task(websocket_listener(stop_event, refresh))
    try:
        while not stop_event.is_set():
            refresh.clear()
            try:
                result = await run_discovery_cycle(redis)
                logger.info("Discovery cycle: %s", result)
            except Exception as exc:
                DISCOVERY_ERRORS.labels("cycle").inc()
                logger.exception("Discovery cycle failed: %s", exc)
            try:
                await asyncio.wait_for(refresh.wait(), timeout=settings.discovery_poll_seconds)
            except TimeoutError:
                pass
    finally:
        await redis.aclose()
        if ws_task:
            ws_task.cancel()
