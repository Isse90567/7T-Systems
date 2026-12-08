from datetime import UTC, datetime
from typing import Any

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.features.notifications.models import Notification


class NotificationRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def save(self, entity: Any) -> Any:
        self.db.add(entity)
        self.db.commit()
        self.db.refresh(entity)
        return entity

    def find_duplicate(
        self, user_id: str, notification_type: str, related_id: str | None
    ) -> Notification | None:
        if not related_id:
            return None
        return self.db.scalar(
            select(Notification).where(
                Notification.user_id == user_id,
                Notification.notification_type == notification_type,
                Notification.related_id == related_id,
            )
        )

    def get_notification(self, notification_id: str) -> Notification | None:
        return self.db.scalar(select(Notification).where(Notification.id == notification_id))

    def list_notifications(
        self,
        user_id: str,
        notification_type: str | None,
        priority: str | None,
        read_status: str | None,
        offset: int,
        limit: int,
    ) -> tuple[list[Notification], int]:
        conditions = [Notification.user_id == user_id]
        if notification_type:
            conditions.append(Notification.notification_type == notification_type)
        if priority:
            conditions.append(Notification.priority == priority)
        if read_status:
            conditions.append(Notification.read_status == read_status)
        total = (
            self.db.scalar(select(func.count()).select_from(Notification).where(*conditions)) or 0
        )
        rows = self.db.scalars(
            select(Notification)
            .where(*conditions)
            .order_by(Notification.created_at.desc())
            .offset(offset)
            .limit(limit)
        ).all()
        return list(rows), total

    def count_unread(self, user_id: str) -> int:
        return (
            self.db.scalar(
                select(func.count())
                .select_from(Notification)
                .where(
                    Notification.user_id == user_id,
                    Notification.read_status == "UNREAD",
                )
            )
            or 0
        )

    def mark_all_read(self, user_id: str) -> int:
        criteria = (
            Notification.user_id == user_id,
            Notification.read_status == "UNREAD",
        )
        count = int(
            self.db.scalar(select(func.count()).select_from(Notification).where(*criteria)) or 0
        )
        self.db.execute(
            update(Notification)
            .where(*criteria)
            .values(read_status="READ", read_at=datetime.now(UTC))
        )
        self.db.commit()
        return count
