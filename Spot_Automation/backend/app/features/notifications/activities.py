from temporalio import activity

from app.core.metrics import track_activity
from app.features.notifications.models import Notification
from app.features.notifications.repositories import NotificationRepository
from app.shared.database.session import SessionLocal


@activity.defn
@track_activity("create_notification")
async def create_notification(payload: dict) -> dict:
    session = SessionLocal()
    try:
        repository = NotificationRepository(session)
        user_id = payload["user_id"]
        notification_type = payload["notification_type"]
        related_id = payload.get("related_id")
        duplicate = repository.find_duplicate(user_id, notification_type, related_id)
        if duplicate is not None:
            return {"created": False, "notification_id": duplicate.id}
        notification = repository.save(
            Notification(
                user_id=user_id,
                title=payload["title"],
                message=payload["message"],
                notification_type=notification_type,
                priority=payload.get("priority", "MEDIUM"),
                related_id=related_id,
            )
        )
        return {"created": True, "notification_id": notification.id}
    finally:
        session.close()
