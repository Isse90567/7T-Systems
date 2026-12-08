from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class RoleSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: str
    role: str
    assigned_by: str | None = None
    created_at: datetime | None = None
    updated_at: datetime | None = None


class CurrentUserSchema(BaseModel):
    user_id: str
    role: str
    email: str | None = None
    permissions: list[str]


class TradingEligibilitySchema(BaseModel):
    eligible: bool
    checks: dict[str, Any]
    reason: str | None = None
