from datetime import datetime
from typing import Literal

from pydantic import BaseModel


class AdminUserListItem(BaseModel):
    user_id: str
    full_name: str
    email: str | None = None
    account_status: str
    role: str


class AdminUserDetailSchema(BaseModel):
    user_id: str
    full_name: str
    email: str | None = None
    phone: str | None = None
    account_status: str
    role: str
    created_at: datetime


class UserAccessSchema(BaseModel):
    user_id: str
    role: str
    account_status: str
    permissions: list[str]


class RoleAssignmentRequest(BaseModel):
    role: Literal["TRADER", "ADMIN"]


class RoleAssignmentResponse(BaseModel):
    user_id: str
    role: str
    assigned_by: str


class PlatformMonitoringOut(BaseModel):
    automation_instances: int
    running_automations: int
    cycles: int
    running_cycles: int
    failed_cycles: int
    cancelled_cycles: int
    completed_with_errors_cycles: int
    decisions: int
    executions: int
    open_positions: int
    notifications: int
