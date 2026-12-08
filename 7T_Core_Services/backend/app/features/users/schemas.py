from datetime import datetime
from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class NotificationPreferencesSchema(BaseModel):
    email: bool = True
    in_app: bool = True


class ProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    user_id: str
    full_name: str
    email: str | None = None
    phone: str | None = None
    profile_picture: str | None = None


class ProfileUpdateRequest(BaseModel):
    full_name: str | None = Field(default=None, max_length=255)
    phone: str | None = Field(default=None, max_length=30)
    profile_picture: str | None = None


class AccountResponse(BaseModel):
    user_id: str
    account_status: str
    created_at: datetime


class AccountStatusResponse(BaseModel):
    user_id: str
    account_status: str
    updated_at: datetime


class AccountDeletionResponse(BaseModel):
    user_id: str
    account_status: str


class AccountStatusUpdateRequest(BaseModel):
    status: Literal["ACTIVE", "INACTIVE", "SUSPENDED", "DELETED"]


class PreferencesResponse(BaseModel):
    language: str
    timezone: str
    theme: str
    notifications: NotificationPreferencesSchema


class PreferencesUpdateRequest(BaseModel):
    language: str | None = Field(default=None, max_length=10)
    timezone: str | None = Field(default=None, max_length=50)
    theme: str | None = Field(default=None, max_length=20)
    notifications: NotificationPreferencesSchema | None = None


class UserListItem(BaseModel):
    user_id: str
    full_name: str
    email: str | None = None
    account_status: str


class UserDetailResponse(BaseModel):
    user_id: str
    full_name: str
    email: str | None = None
    phone: str | None = None
    account_status: str
    created_at: datetime
