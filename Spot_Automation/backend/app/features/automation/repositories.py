from datetime import UTC, datetime
from typing import Any, cast

from sqlalchemy import func, select, update
from sqlalchemy.engine import CursorResult
from sqlalchemy.orm import Session

from app.features.automation.models import (
    AutomationCycle,
    AutomationCyclePair,
    AutomationInstance,
)
from app.features.notifications.models import Notification
from app.features.trading.models import OpenPosition, TradeExecution, TradingDecisionModel


class AutomationRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_instance(self, user_id: str) -> AutomationInstance | None:
        return self.db.scalar(
            select(AutomationInstance).where(AutomationInstance.user_id == user_id)
        )

    def get_or_create_instance(self, user_id: str) -> AutomationInstance:
        instance = self.get_instance(user_id)
        if instance is not None:
            return instance
        instance = AutomationInstance(user_id=user_id, automation_status="STOPPED")
        self.db.add(instance)
        self.db.commit()
        self.db.refresh(instance)
        return instance

    def save(self, instance: AutomationInstance, **values: Any) -> AutomationInstance:
        for key, value in values.items():
            setattr(instance, key, value)
        self.db.commit()
        self.db.refresh(instance)
        return instance

    def next_cycle_number(self, automation_id: str) -> int:
        value = self.db.scalar(
            select(func.coalesce(func.max(AutomationCycle.cycle_number), 0)).where(
                AutomationCycle.automation_id == automation_id
            )
        )
        return int(value or 0) + 1

    def create_cycle(
        self,
        automation_id: str,
        cycle_number: int,
        scheduled_at: datetime,
        user_id: str | None = None,
        workflow_id: str | None = None,
        run_id: str | None = None,
    ) -> AutomationCycle:
        if workflow_id and run_id:
            existing = self.db.scalar(
                select(AutomationCycle).where(
                    AutomationCycle.workflow_id == workflow_id,
                    AutomationCycle.run_id == run_id,
                )
            )
            if existing is not None:
                return existing
        cycle = AutomationCycle(
            automation_id=automation_id,
            cycle_number=cycle_number,
            cycle_status="RUNNING",
            scheduled_at=scheduled_at,
            started_at=datetime.now(UTC),
            user_id=user_id,
            workflow_id=workflow_id,
            run_id=run_id,
        )
        self.db.add(cycle)
        self.db.commit()
        self.db.refresh(cycle)
        return cycle

    def reconcile_stale_cycles(self, automation_id: str, cutoff: datetime) -> int:
        result = cast(
            CursorResult[Any],
            self.db.execute(
                update(AutomationCycle)
                .where(
                    AutomationCycle.automation_id == automation_id,
                    AutomationCycle.cycle_status == "RUNNING",
                    AutomationCycle.started_at < cutoff,
                )
                .values(
                    cycle_status="FAILED",
                    error_details="Cycle finalization did not complete.",
                    completed_at=datetime.now(UTC),
                )
            ),
        )
        self.db.commit()
        return result.rowcount or 0

    def upsert_pair_result(
        self,
        cycle_id: str,
        symbol: str,
        pair_status: str,
        decision: str | None = None,
        signal_id: str | None = None,
        execution_result: dict[str, Any] | None = None,
        error_details: str | None = None,
    ) -> AutomationCyclePair:
        record = self.db.scalar(
            select(AutomationCyclePair).where(
                AutomationCyclePair.cycle_id == cycle_id,
                AutomationCyclePair.symbol == symbol,
            )
        )
        if record is None:
            record = AutomationCyclePair(
                cycle_id=cycle_id,
                symbol=symbol,
                pair_status=pair_status,
                decision=decision,
                signal_id=signal_id,
                execution_result=execution_result,
                error_details=error_details,
            )
            self.db.add(record)
        else:
            record.pair_status = pair_status
            record.decision = decision
            record.signal_id = signal_id
            record.execution_result = execution_result
            record.error_details = error_details
        self.db.commit()
        self.db.refresh(record)
        return record

    def get_running_cycle(self, automation_id: str) -> AutomationCycle | None:
        return self.db.scalar(
            select(AutomationCycle).where(
                AutomationCycle.automation_id == automation_id,
                AutomationCycle.cycle_status == "RUNNING",
            )
        )

    def get_cycle(self, cycle_id: str) -> AutomationCycle | None:
        return self.db.get(AutomationCycle, cycle_id)

    def list_pair_results(self, cycle_id: str) -> list[AutomationCyclePair]:
        return list(
            self.db.scalars(
                select(AutomationCyclePair)
                .where(AutomationCyclePair.cycle_id == cycle_id)
                .order_by(AutomationCyclePair.symbol)
            ).all()
        )

    def update_cycle(
        self,
        cycle_id: str,
        status: str,
        error: str | None = None,
        completed_at: datetime | None = None,
    ) -> AutomationCycle | None:
        cycle = self.get_cycle(cycle_id)
        if cycle is None:
            return None
        cycle.cycle_status = status
        cycle.error_details = error
        cycle.completed_at = completed_at
        if cycle.automation_id:
            instance = self.db.get(AutomationInstance, cycle.automation_id)
            if instance is not None:
                instance.last_cycle_at = cycle.started_at
        self.db.commit()
        self.db.refresh(cycle)
        return cycle

    def list_cycles(
        self, automation_id: str, offset: int, limit: int
    ) -> tuple[list[AutomationCycle], int]:
        total = int(
            self.db.scalar(
                select(func.count())
                .select_from(AutomationCycle)
                .where(AutomationCycle.automation_id == automation_id)
            )
            or 0
        )
        rows = list(
            self.db.scalars(
                select(AutomationCycle)
                .where(AutomationCycle.automation_id == automation_id)
                .order_by(AutomationCycle.cycle_number.desc())
                .offset(offset)
                .limit(limit)
            ).all()
        )
        return rows, total

    def count_cycles_by_status(
        self, automation_id: str, status: str | tuple[str, ...] | list[str]
    ) -> int:
        status_condition = (
            AutomationCycle.cycle_status.in_(status)
            if isinstance(status, (tuple, list))
            else AutomationCycle.cycle_status == status
        )
        return int(
            self.db.scalar(
                select(func.count())
                .select_from(AutomationCycle)
                .where(
                    AutomationCycle.automation_id == automation_id,
                    status_condition,
                )
            )
            or 0
        )

    def last_completed_cycle(self, automation_id: str) -> AutomationCycle | None:
        return self.db.scalar(
            select(AutomationCycle)
            .where(
                AutomationCycle.automation_id == automation_id,
                AutomationCycle.cycle_status.in_(("COMPLETED", "COMPLETED_WITH_ERRORS")),
            )
            .order_by(AutomationCycle.cycle_number.desc())
        )

    def platform_counts(self) -> dict[str, int]:
        def count(model: Any, *conditions: Any) -> int:
            query = select(func.count()).select_from(model)
            if conditions:
                query = query.where(*conditions)
            return int(self.db.scalar(query) or 0)

        return {
            "automation_instances": count(AutomationInstance),
            "running_automations": count(
                AutomationInstance, AutomationInstance.automation_status == "RUNNING"
            ),
            "cycles": count(AutomationCycle),
            "running_cycles": count(AutomationCycle, AutomationCycle.cycle_status == "RUNNING"),
            "failed_cycles": count(AutomationCycle, AutomationCycle.cycle_status == "FAILED"),
            "cancelled_cycles": count(AutomationCycle, AutomationCycle.cycle_status == "CANCELLED"),
            "completed_with_errors_cycles": count(
                AutomationCycle, AutomationCycle.cycle_status == "COMPLETED_WITH_ERRORS"
            ),
            "decisions": count(TradingDecisionModel),
            "executions": count(TradeExecution),
            "open_positions": count(OpenPosition),
            "notifications": count(Notification),
        }
