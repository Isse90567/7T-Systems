from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class NotificationGenerateRequest(BaseModel):
    user_id: str
    title: str = Field(min_length=1, max_length=255)
    message: str = Field(min_length=1)
    notification_type: Literal[
        "TRADING", "AUTOMATION", "EXCHANGE", "SUBSCRIPTION", "SYSTEM", "SECURITY"
    ]
    priority: Literal["LOW", "MEDIUM", "HIGH", "CRITICAL"] = "MEDIUM"
    related_id: str | None = None


class NotificationSchema(BaseModel):
    notification_id: str
    title: str
    message: str
    notification_type: str
    priority: str
    read_status: str
    related_id: str | None = None
    created_at: datetime
    read_at: datetime | None = None


class UnreadCountSchema(BaseModel):
    count: int


class ReadAllSchema(BaseModel):
    updated: int
