from datetime import datetime

from sqlalchemy import Boolean, DateTime, ForeignKey, String, Text, func
from sqlalchemy.orm import Mapped, mapped_column

from app.shared.database.base import Base, TimestampMixin, UUIDMixin


class ExchangeProvider(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "exchange_providers"

    name: Mapped[str] = mapped_column(String(100), nullable=False, unique=True, index=True)
    status: Mapped[str] = mapped_column(String(20), nullable=False, default="ACTIVE")


class ExchangeAccount(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "exchange_accounts"

    user_id: Mapped[str] = mapped_column(String, nullable=False, index=True)
    provider_id: Mapped[str] = mapped_column(
        ForeignKey("exchange_providers.id"), nullable=False, index=True
    )
    account_name: Mapped[str] = mapped_column(String(100), nullable=False)
    connection_status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="DISCONNECTED", index=True
    )


class ExchangeCredential(Base, UUIDMixin, TimestampMixin):
    __tablename__ = "exchange_api_credentials"

    account_id: Mapped[str] = mapped_column(
        ForeignKey("exchange_accounts.id"), nullable=False, unique=True, index=True
    )
    api_key_encrypted: Mapped[str] = mapped_column(Text, nullable=False)
    api_secret_encrypted: Mapped[str] = mapped_column(Text, nullable=False)
    credential_status: Mapped[str] = mapped_column(
        String(20), nullable=False, default="INVALID", index=True
    )
    last_validated_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )


class ExchangeConnectionLog(Base, UUIDMixin):
    __tablename__ = "exchange_connection_logs"

    account_id: Mapped[str] = mapped_column(
        ForeignKey("exchange_accounts.id"), nullable=False, index=True
    )
    connection_status: Mapped[str] = mapped_column(String(20), nullable=False)
    api_permissions_valid: Mapped[bool] = mapped_column(Boolean, nullable=False)
    error_details: Mapped[str | None] = mapped_column(Text, nullable=True)
    tested_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
