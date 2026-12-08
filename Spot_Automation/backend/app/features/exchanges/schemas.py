from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class ProviderSchema(BaseModel):
    provider_id: str
    name: str
    status: str


class ProviderCreateRequest(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    status: Literal["ACTIVE", "INACTIVE"] = "ACTIVE"


class ProviderUpdateRequest(BaseModel):
    name: str | None = Field(default=None, max_length=100)


class ProviderStatusRequest(BaseModel):
    status: Literal["ACTIVE", "INACTIVE"]


class AccountCreateRequest(BaseModel):
    provider_id: str
    account_name: str = Field(min_length=1, max_length=100)


class AccountSchema(BaseModel):
    account_id: str
    provider_id: str
    account_name: str
    connection_status: str


class AccountUpdateRequest(BaseModel):
    account_name: str = Field(min_length=1, max_length=100)


class CredentialRequest(BaseModel):
    api_key: str = Field(min_length=1)
    api_secret: str = Field(min_length=1)


class CredentialStatusSchema(BaseModel):
    credential_status: str
    last_validated_at: datetime | None = None


class ConnectionTestSchema(BaseModel):
    account_id: str
    connection_status: str
    api_permissions_valid: bool
    tested_at: datetime


class ConnectionStatusSchema(BaseModel):
    account_id: str
    connection_status: str
    credential_status: str | None = None
    last_validated_at: datetime | None = None


class ConnectionHealthSchema(BaseModel):
    account_id: str
    connection_status: str
    healthy: bool
    last_tested_at: datetime | None = None
    error_details: str | None = None
