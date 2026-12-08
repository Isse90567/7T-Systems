from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy.orm import Session
from temporalio.service import RPCError, RPCStatusCode

from app.core.config import get_settings, parse_csv
from app.core.errors import ConflictError, ForbiddenError, ResourceNotFoundError
from app.core.security import UserContext
from app.features.authentication.services import AuthenticationService
from app.features.automation.repositories import AutomationRepository
from app.features.trading.workflows.client import get_client
from app.features.trading.workflows.inputs import TradingWorkflowInput
from app.features.trading.workflows.trading_workflow import TradingWorkflow


class AutomationService:
    def __init__(self, db: Session) -> None:
        self.repository = AutomationRepository(db)

    async def start(self, user: UserContext) -> dict[str, Any]:
        eligibility = AuthenticationService(self.repository.db).get_trading_eligibility(user)
        if not eligibility.eligible:
            raise ForbiddenError(f"Trading is not authorized: {eligibility.reason}")

        instance = self.repository.get_or_create_instance(user.user_id)
        if instance.automation_status == "RUNNING":
            raise ConflictError("Automation is already running.")

        schedule_id = f"automation-{user.user_id}"
        workflow_id = f"trading-cycles-{user.user_id}"
        next_cycle = self._next_boundary()
        instance = self.repository.save(
            instance,
            automation_status="RUNNING",
            started_at=datetime.now(UTC),
            stopped_at=None,
            next_cycle_at=next_cycle,
            schedule_id=schedule_id,
            workflow_id=workflow_id,
        )
        try:
            await self._ensure_schedule(schedule_id, user.user_id)
        except Exception:
            self.repository.save(
                instance,
                automation_status="STOPPED",
                stopped_at=datetime.now(UTC),
                next_cycle_at=None,
            )
            raise
        return self._status_payload(instance)

    async def stop(self, user: UserContext) -> dict[str, Any]:
        instance = self.repository.get_instance(user.user_id)
        if instance is None:
            return {"automation_status": "STOPPED"}
        client = await get_client()
        schedule_id = instance.schedule_id or f"automation-{user.user_id}"
        await client.get_schedule_handle(schedule_id).pause(note="Trader stopped automation.")
        workflow_id = instance.workflow_id or f"trading-cycles-{user.user_id}"
        try:
            await client.get_workflow_handle(workflow_id).signal(TradingWorkflow.request_stop)
        except RPCError as exc:
            if exc.status != RPCStatusCode.NOT_FOUND:
                raise
        instance = self.repository.save(
            instance,
            automation_status="STOPPED",
            stopped_at=datetime.now(UTC),
            next_cycle_at=None,
        )
        return self._status_payload(instance)

    def status(self, user_id: str) -> dict[str, Any]:
        instance = self.repository.get_or_create_instance(user_id)
        payload = self._status_payload(instance)
        running = self.repository.get_running_cycle(instance.id)
        payload["current_cycle_status"] = running.cycle_status if running else None
        return payload

    def list_cycles(self, user_id: str, offset: int, limit: int) -> tuple[list[Any], int]:
        instance = self.repository.get_or_create_instance(user_id)
        return self.repository.list_cycles(instance.id, offset, limit)

    def get_cycle(self, user: UserContext, cycle_id: str) -> Any:
        cycle = self.repository.get_cycle(cycle_id)
        if cycle is None:
            raise ResourceNotFoundError("Cycle not found.")
        if user.role != "ADMIN":
            instance = self.repository.get_instance(user.user_id)
            if instance is None or instance.id != cycle.automation_id:
                raise ResourceNotFoundError("Cycle not found.")
        return cycle

    def list_pair_results(self, cycle_id: str) -> list[Any]:
        return self.repository.list_pair_results(cycle_id)

    def monitoring(self, user_id: str) -> dict[str, Any]:
        instance = self.repository.get_or_create_instance(user_id)
        last = self.repository.last_completed_cycle(instance.id)
        return {
            "automation_status": instance.automation_status,
            "last_completed_cycle": last,
            "next_scheduled_cycle": instance.next_cycle_at,
            "failed_cycles": self.repository.count_cycles_by_status(instance.id, "FAILED"),
            "skipped_cycles": self.repository.count_cycles_by_status(instance.id, "SKIPPED"),
            "completed_with_errors_cycles": self.repository.count_cycles_by_status(
                instance.id, "COMPLETED_WITH_ERRORS"
            ),
            "cancelled_cycles": self.repository.count_cycles_by_status(instance.id, "CANCELLED"),
        }

    async def _ensure_schedule(self, schedule_id: str, user_id: str) -> None:
        from temporalio.client import (
            Schedule,
            ScheduleActionStartWorkflow,
            ScheduleIntervalSpec,
            ScheduleOverlapPolicy,
            SchedulePolicy,
            ScheduleSpec,
        )

        settings = get_settings()
        symbols = tuple(parse_csv(settings.market_data_symbols))
        client = await get_client()
        try:
            handle = client.get_schedule_handle(schedule_id)
            await handle.unpause(note="Trader started automation.")
            return
        except Exception:
            pass

        await client.create_schedule(
            schedule_id,
            Schedule(
                action=ScheduleActionStartWorkflow(
                    TradingWorkflow.run,
                    arg=TradingWorkflowInput(user_id=user_id, symbols=symbols),
                    id=f"trading-cycles-{user_id}",
                    task_queue=settings.temporal_task_queue,
                ),
                spec=ScheduleSpec(intervals=[ScheduleIntervalSpec(every=timedelta(minutes=20))]),
                policy=SchedulePolicy(overlap=ScheduleOverlapPolicy.SKIP),
            ),
            trigger_immediately=True,
        )

    @staticmethod
    def _next_boundary(now: datetime | None = None) -> datetime:
        now = now or datetime.now(UTC)
        minutes = 20 - (now.minute % 20)
        return (now + timedelta(minutes=minutes)).replace(second=0, microsecond=0)

    @staticmethod
    def _status_payload(instance: Any) -> dict[str, Any]:
        return {
            "automation_status": instance.automation_status,
            "started_at": instance.started_at,
            "stopped_at": instance.stopped_at,
            "last_cycle_at": instance.last_cycle_at,
            "next_cycle_at": instance.next_cycle_at,
        }
