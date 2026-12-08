from typing import Any

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session

from app.features.exchanges.models import (
    ExchangeAccount,
    ExchangeConnectionLog,
    ExchangeCredential,
    ExchangeProvider,
)


class ExchangeRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def save(self, entity: Any) -> Any:
        self.db.add(entity)
        self.db.commit()
        self.db.refresh(entity)
        return entity

    def list_providers(self, active_only: bool = False) -> list[ExchangeProvider]:
        query = select(ExchangeProvider)
        if active_only:
            query = query.where(ExchangeProvider.status == "ACTIVE")
        return list(self.db.scalars(query.order_by(ExchangeProvider.name)).all())

    def get_provider(self, provider_id: str) -> ExchangeProvider | None:
        return self.db.scalar(select(ExchangeProvider).where(ExchangeProvider.id == provider_id))

    def list_accounts(
        self,
        user_id: str | None,
        status: str | None,
        provider_id: str | None,
        offset: int,
        limit: int,
    ) -> tuple[list[ExchangeAccount], int]:
        conditions = []
        if user_id:
            conditions.append(ExchangeAccount.user_id == user_id)
        if status:
            conditions.append(ExchangeAccount.connection_status == status)
        if provider_id:
            conditions.append(ExchangeAccount.provider_id == provider_id)
        total = (
            self.db.scalar(select(func.count()).select_from(ExchangeAccount).where(*conditions))
            or 0
        )
        rows = self.db.scalars(
            select(ExchangeAccount)
            .where(*conditions)
            .order_by(ExchangeAccount.created_at.desc())
            .offset(offset)
            .limit(limit)
        ).all()
        return list(rows), total

    def get_account(self, account_id: str) -> ExchangeAccount | None:
        return self.db.scalar(select(ExchangeAccount).where(ExchangeAccount.id == account_id))

    def get_valid_connection(self, user_id: str) -> ExchangeAccount | None:
        return self.db.scalar(
            select(ExchangeAccount)
            .join(ExchangeCredential, ExchangeCredential.account_id == ExchangeAccount.id)
            .where(
                ExchangeAccount.user_id == user_id,
                ExchangeAccount.connection_status == "CONNECTED",
                ExchangeCredential.credential_status == "VALID",
            )
        )

    def get_credential(self, account_id: str) -> ExchangeCredential | None:
        return self.db.scalar(
            select(ExchangeCredential).where(ExchangeCredential.account_id == account_id)
        )

    def delete_credential(self, account_id: str) -> None:
        self.db.execute(
            delete(ExchangeCredential).where(ExchangeCredential.account_id == account_id)
        )
        self.db.commit()

    def create_log(
        self,
        account_id: str,
        connection_status: str,
        api_permissions_valid: bool,
        error_details: str | None = None,
    ) -> ExchangeConnectionLog:
        return self.save(
            ExchangeConnectionLog(
                account_id=account_id,
                connection_status=connection_status,
                api_permissions_valid=api_permissions_valid,
                error_details=error_details,
            )
        )

    def get_last_log(self, account_id: str) -> ExchangeConnectionLog | None:
        return self.db.scalar(
            select(ExchangeConnectionLog)
            .where(ExchangeConnectionLog.account_id == account_id)
            .order_by(ExchangeConnectionLog.tested_at.desc())
        )
