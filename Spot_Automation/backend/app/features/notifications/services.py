import secrets
from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.core.errors import ForbiddenError, ResourceNotFoundError
from app.core.security import UserContext
from app.features.notifications.models import Notification
from app.features.notifications.repositories import NotificationRepository
from app.features.notifications.schemas import (
    NotificationGenerateRequest,
    NotificationSchema,
    ReadAllSchema,
    UnreadCountSchema,
)


class NotificationService:
    def __init__(self, db: Session) -> None:
        self.repo = NotificationRepository(db)

    def generate(
        self,
        payload: NotificationGenerateRequest,
        provided_key: str | None,
        expected_key: str,
    ) -> NotificationSchema:
        self.verify_internal_key(provided_key, expected_key)
        existing = self.repo.find_duplicate(
            payload.user_id, payload.notification_type, payload.related_id
        )
        if existing:
            return self._schema(existing)
        notification = self.repo.save(
            Notification(
                user_id=payload.user_id,
                title=payload.title,
                message=payload.message,
                notification_type=payload.notification_type,
                priority=payload.priority,
                read_status="UNREAD",
                related_id=payload.related_id,
            )
        )
        return self._schema(notification)

    def list_notifications(
        self,
        user: UserContext,
        notification_type: str | None,
        priority: str | None,
        read_status: str | None,
        offset: int,
        limit: int,
    ) -> tuple[list[NotificationSchema], int]:
        rows, total = self.repo.list_notifications(
            user.user_id, notification_type, priority, read_status, offset, limit
        )
        return [self._schema(row) for row in rows], total

    def get_notification(self, user: UserContext, notification_id: str) -> NotificationSchema:
        return self._schema(self._owned_notification(user, notification_id))

    def unread_count(self, user: UserContext) -> UnreadCountSchema:
        return UnreadCountSchema(count=self.repo.count_unread(user.user_id))

    def mark_read(self, user: UserContext, notification_id: str) -> NotificationSchema:
        notification = self._owned_notification(user, notification_id)
        notification.read_status = "READ"
        notification.read_at = datetime.now(UTC)
        return self._schema(self.repo.save(notification))

    def mark_unread(self, user: UserContext, notification_id: str) -> NotificationSchema:
        notification = self._owned_notification(user, notification_id)
        notification.read_status = "UNREAD"
        notification.read_at = None
        return self._schema(self.repo.save(notification))

    def mark_all_read(self, user: UserContext) -> ReadAllSchema:
        return ReadAllSchema(updated=self.repo.mark_all_read(user.user_id))

    @staticmethod
    def verify_internal_key(provided_key: str | None, expected_key: str) -> None:
        if (
            not provided_key
            or not expected_key
            or not secrets.compare_digest(provided_key, expected_key)
        ):
            raise ForbiddenError("Internal API key is invalid.")

    def _owned_notification(self, user: UserContext, notification_id: str) -> Notification:
        notification = self.repo.get_notification(notification_id)
        if notification is None:
            raise ResourceNotFoundError("Notification not found.")
        if notification.user_id != user.user_id:
            raise ForbiddenError()
        return notification

    @staticmethod
    def _schema(notification: Notification) -> NotificationSchema:
        return NotificationSchema(
            notification_id=notification.id,
            title=notification.title,
            message=notification.message,
            notification_type=notification.notification_type,
            priority=notification.priority,
            read_status=notification.read_status,
            related_id=notification.related_id,
            created_at=notification.created_at,
            read_at=notification.read_at,
        )
