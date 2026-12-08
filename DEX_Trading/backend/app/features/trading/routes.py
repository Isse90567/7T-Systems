import json
import logging
from datetime import datetime
from typing import Any

from fastapi import APIRouter, Depends, Header, Query, WebSocket, WebSocketDisconnect
from redis.exceptions import RedisError
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.redis import create_redis
from app.core.responses import paginated, success
from app.core.security import (
    UserContext,
    decode_token,
    get_current_user,
    require_active_subscription,
)
from app.features.trading import services
from app.features.trading.schemas import ApprovalIn, ConnectWalletIn
from app.infrastructure.core_services.client import CoreServicesClient
from app.shared.database.session import get_db

router = APIRouter(prefix="/api/v1/trading", tags=["trading"])
logger = logging.getLogger(__name__)


@router.get("/wallet")
def get_wallet(
    wallet_address: str | None = Query(default=None),
    user: UserContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Any:
    return success(services.get_wallet(db, user.user_id, wallet_address).model_dump())


@router.post("/wallet/connect")
def connect_wallet(
    payload: ConnectWalletIn,
    user: UserContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Any:
    wallet = services.connect_wallet(
        db, user.user_id, payload.wallet_address, payload.challenge_token, payload.signature
    )
    return success(wallet.model_dump())


@router.delete("/wallet/disconnect")
def disconnect_wallet(
    user: UserContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Any:
    return success(services.disconnect_wallet(db, user.user_id).model_dump())


@router.get("/wallet/balance")
async def wallet_balance(
    user: UserContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Any:
    return success((await services.get_balance(db, user.user_id)).model_dump())


@router.get("/status")
def trading_status(
    user: UserContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Any:
    return success(services.status(db, user.user_id).model_dump())


@router.get("/subscription")
def get_subscription(
    authorization: str | None = Header(default=None),
    user: UserContext = Depends(get_current_user),
) -> Any:
    token = authorization.split(" ", 1)[-1].strip() if authorization else None
    return success(CoreServicesClient().subscription(token) or {})


@router.post("/enable")
def enable_trading(
    user: UserContext = Depends(require_active_subscription),
    db: Session = Depends(get_db),
) -> Any:
    return success(services.set_trading(db, user.user_id, True).model_dump())


@router.post("/disable")
def disable_trading(
    user: UserContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Any:
    return success(services.set_trading(db, user.user_id, False).model_dump())


@router.get("/executions")
def list_executions(
    status_filter: str | None = Query(default=None, alias="status"),
    token: str | None = Query(default=None),
    start_date: datetime | None = Query(default=None),
    end_date: datetime | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
    user: UserContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Any:
    items, total = services.list_executions(
        db,
        user.user_id,
        status_filter,
        token,
        start_date,
        end_date,
        (page - 1) * limit,
        limit,
    )
    return paginated([item.model_dump() for item in items], total, page, limit)


@router.get("/executions/{execution_id}")
def execution_detail(
    execution_id: str,
    user: UserContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Any:
    return success(services.get_execution(db, user.user_id, execution_id).model_dump())


@router.post("/executions/{execution_id}/approve")
async def approve_execution(
    execution_id: str,
    payload: ApprovalIn,
    user: UserContext = Depends(require_active_subscription),
    db: Session = Depends(get_db),
) -> Any:
    result = await services.approve_execution(
        db, user.user_id, execution_id, payload.approval_token, payload.signed_transaction
    )
    return success(result.model_dump())


@router.get("/discoveries")
def discoveries(
    decision: str | None = Query(default=None),
    token: str | None = Query(default=None),
    page: int = Query(default=1, ge=1),
    limit: int = Query(default=20, ge=1, le=100),
    user: UserContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Any:
    items, total = services.list_discoveries(db, decision, token, (page - 1) * limit, limit)
    return paginated([item.model_dump() for item in items], total, page, limit)


@router.get("/dashboard")
def dashboard(
    user: UserContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Any:
    trading = services.status(db, user.user_id)
    items, total = services.list_executions(db, user.user_id, None, None, None, None, 0, 5)
    return success(
        {
            "status": trading.model_dump(),
            "recent_executions": [item.model_dump() for item in items],
            "total_executions": total,
        }
    )


@router.get("/notifications")
def notifications(
    user: UserContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Any:
    items, _ = services.list_executions(db, user.user_id, None, None, None, None, 0, 20)
    messages = {
        "PENDING": ("Trade queued", "A qualified token is waiting for preparation.", "info"),
        "AWAITING_APPROVAL": (
            "Wallet approval required",
            "A qualified token is ready for your approval.",
            "warning",
        ),
        "AWAITING_SIGNATURE": (
            "Signature required",
            "Prepared swap is waiting for your wallet signature.",
            "warning",
        ),
        "PROCESSING": (
            "Verifying transaction",
            "Your transaction was submitted and is being verified.",
            "info",
        ),
        "SUCCESS": ("Purchase confirmed", "The transaction was confirmed on Solana.", "success"),
        "FAILED": (
            "Purchase failed",
            "The transaction failed. Check the execution details.",
            "error",
        ),
        "EXPIRED": (
            "Evaluation expired",
            "The token evaluation expired before execution.",
            "warning",
        ),
    }
    output = []
    for item in items:
        title, message, level = messages.get(item.status, ("Trade update", item.status, "info"))
        output.append(
            {
                "id": f"{item.id}:{item.status}",
                "execution_id": item.id,
                "title": title,
                "message": f"{item.token_symbol or item.token_address}: {message}",
                "level": level,
                "created_at": (item.completed_at or item.started_at or item.created_at).isoformat(),
                "read": item.status in {"SUCCESS", "FAILED", "EXPIRED"},
            }
        )
    return success(output)


def _websocket_user(token: str | None) -> str | None:
    settings = get_settings()
    if not token:
        return None
    if settings.dev_auth_token and token == settings.dev_auth_token:
        return settings.dev_auth_user_id
    try:
        return str(decode_token(token, settings).get("sub") or "")
    except Exception:
        return None


@router.websocket("/ws")
async def trading_ws(websocket: WebSocket, token: str | None = Query(default=None)) -> None:
    user_id = _websocket_user(token)
    if not user_id:
        await websocket.close(code=1008)
        return
    settings = get_settings()
    await websocket.accept()
    redis = create_redis()
    pubsub = None
    try:
        pubsub = redis.pubsub()
        await pubsub.subscribe(settings.redis_key_prefix + "events")
        while True:
            message = await pubsub.get_message(ignore_subscribe_messages=True, timeout=1.0)
            if message and message.get("data"):
                try:
                    event = json.loads(message["data"])
                except (TypeError, ValueError):
                    continue
                owner = (event.get("data") or {}).get("user_id")
                if event.get("type", "").startswith("execution") and owner != user_id:
                    continue
                await websocket.send_text(message["data"])
    except WebSocketDisconnect:
        pass
    except RedisError as exc:
        logger.warning("Redis pub/sub unavailable for websocket (%s)", type(exc).__name__)
        try:
            await websocket.close(code=1011)
        except RuntimeError:
            pass
    finally:
        if pubsub is not None:
            try:
                await pubsub.unsubscribe(settings.redis_key_prefix + "events")
                await pubsub.aclose()
            except RedisError:
                pass
        try:
            await redis.aclose()
        except RedisError:
            pass
