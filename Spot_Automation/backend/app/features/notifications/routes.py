from fastapi import APIRouter, Depends, Header
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.pagination import Pagination
from app.core.responses import paginated, success
from app.core.security import UserContext, get_current_user
from app.features.notifications.schemas import NotificationGenerateRequest
from app.features.notifications.services import NotificationService
from app.shared.database.session import get_db

router = APIRouter(prefix="/api/v2/notifications", tags=["Notifications"])


@router.post("/internal/generate")
def generate_notification(
    payload: NotificationGenerateRequest,
    x_internal_api_key: str | None = Header(default=None, alias="X-Internal-API-Key"),
    settings: Settings = Depends(get_settings),
    db: Session = Depends(get_db),
) -> JSONResponse:
    data = NotificationService(db).generate(payload, x_internal_api_key, settings.metrics_token)
    return success(jsonable_encoder(data))


@router.get("/unread/count")
def unread_count(
    user: UserContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JSONResponse:
    return success(jsonable_encoder(NotificationService(db).unread_count(user)))


@router.patch("/read-all")
def mark_all_read(
    user: UserContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JSONResponse:
    return success(jsonable_encoder(NotificationService(db).mark_all_read(user)))


@router.get("")
def list_notifications(
    type: str | None = None,
    priority: str | None = None,
    read_status: str | None = None,
    pagination: Pagination = Depends(),
    user: UserContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JSONResponse:
    items, total = NotificationService(db).list_notifications(
        user, type, priority, read_status, pagination.offset, pagination.limit
    )
    return paginated(jsonable_encoder(items), total, pagination.page, pagination.limit)


@router.get("/{notification_id}")
def get_notification(
    notification_id: str,
    user: UserContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JSONResponse:
    data = NotificationService(db).get_notification(user, notification_id)
    return success(jsonable_encoder(data))


@router.patch("/{notification_id}/read")
def mark_read(
    notification_id: str,
    user: UserContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JSONResponse:
    data = NotificationService(db).mark_read(user, notification_id)
    return success(jsonable_encoder(data))


@router.patch("/{notification_id}/unread")
def mark_unread(
    notification_id: str,
    user: UserContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JSONResponse:
    data = NotificationService(db).mark_unread(user, notification_id)
    return success(jsonable_encoder(data))
