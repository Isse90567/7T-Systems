from datetime import datetime
from typing import Any

from sqlalchemy.orm import Session

from app.core.errors import ForbiddenError, ResourceNotFoundError
from app.core.security import UserContext
from app.features.trading import repositories as repo
from app.features.trading.schemas import DecisionOut, ExecutionOut


class TradingService:
    def __init__(self, db: Session) -> None:
        self.db = db

    @staticmethod
    def _scope(user: UserContext) -> str | None:
        return None if user.role == "ADMIN" else user.user_id

    def dashboard(self, user: UserContext) -> dict:
        scope = self._scope(user)
        counts: dict[str, Any] = dict(repo.dashboard_counts(self.db, scope))
        decisions, _ = repo.list_decisions(self.db, scope, None, None, None, None, 0, 10)
        counts["last_decisions"] = [
            DecisionOut.model_validate(item).model_dump(mode="json") for item in decisions
        ]
        return counts

    def list_decisions(
        self,
        user: UserContext,
        symbol: str | None,
        decision: str | None,
        start_date: datetime | None,
        end_date: datetime | None,
        offset: int,
        limit: int,
    ) -> tuple[list[dict], int]:
        rows, total = repo.list_decisions(
            self.db,
            self._scope(user),
            symbol,
            decision,
            start_date,
            end_date,
            offset,
            limit,
        )
        return [DecisionOut.model_validate(row).model_dump(mode="json") for row in rows], total

    def get_decision(self, user: UserContext, decision_id: str) -> dict:
        row = repo.get_decision(self.db, decision_id)
        if row is None:
            raise ResourceNotFoundError("Decision not found.")
        self._check_owner(user, row.user_id)
        return DecisionOut.model_validate(row).model_dump(mode="json")

    def list_executions(
        self,
        user: UserContext,
        symbol: str | None,
        status: str | None,
        start_date: datetime | None,
        end_date: datetime | None,
        offset: int,
        limit: int,
    ) -> tuple[list[dict], int]:
        rows, total = repo.list_executions(
            self.db,
            self._scope(user),
            symbol,
            status,
            start_date,
            end_date,
            offset,
            limit,
        )
        return [ExecutionOut.model_validate(row).model_dump(mode="json") for row in rows], total

    def get_execution(self, user: UserContext, execution_id: str) -> dict:
        row = repo.get_execution(self.db, execution_id)
        if row is None:
            raise ResourceNotFoundError("Execution not found.")
        self._check_owner(user, row.user_id)
        return ExecutionOut.model_validate(row).model_dump(mode="json")

    @staticmethod
    def _check_owner(user: UserContext, owner_id: str) -> None:
        if user.role != "ADMIN" and user.user_id != owner_id:
            raise ForbiddenError()
