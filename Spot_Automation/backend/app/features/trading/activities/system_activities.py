from datetime import UTC, datetime, timedelta
from typing import Any

from temporalio import activity

from app.core.metrics import (
    record_safety_issue,
    record_workflow_run,
    track_activity,
)
from app.features.automation.repositories import AutomationRepository
from app.shared.database.session import SessionLocal

STALE_CYCLE_AFTER = timedelta(hours=2)


@activity.defn
@track_activity("create_cycle")
async def create_cycle(
    user_id: str,
    scheduled_at: str,
    workflow_id: str | None = None,
    run_id: str | None = None,
) -> dict:
    session = SessionLocal()
    try:
        repository = AutomationRepository(session)
        instance = repository.get_or_create_instance(user_id)
        repository.reconcile_stale_cycles(
            instance.id, datetime.now(UTC) - STALE_CYCLE_AFTER
        )
        if instance.automation_status != "RUNNING":
            return {"cycle_id": None, "status": "SKIPPED"}
        running = repository.get_running_cycle(instance.id)
        if running is not None:
            return {"cycle_id": None, "status": "SKIPPED"}
        cycle = repository.create_cycle(
            instance.id,
            repository.next_cycle_number(instance.id),
            datetime.fromisoformat(scheduled_at),
            user_id=user_id,
            workflow_id=workflow_id,
            run_id=run_id,
        )
        repository.save(instance, last_cycle_at=cycle.started_at)
        return {"cycle_id": cycle.id, "status": "RUNNING"}
    finally:
        session.close()


@activity.defn
@track_activity("update_cycle_status")
async def update_cycle_status(cycle_id: str, status: str, error: str | None = None) -> dict:
    session = SessionLocal()
    try:
        cycle = AutomationRepository(session).update_cycle(
            cycle_id,
            status,
            error=error,
            completed_at=datetime.now(UTC)
            if status in ("COMPLETED", "COMPLETED_WITH_ERRORS", "FAILED", "CANCELLED", "SKIPPED")
            else None,
        )
        final_status = cycle.cycle_status if cycle else status
        duration = (
            (cycle.completed_at - cycle.started_at).total_seconds()
            if cycle is not None and cycle.completed_at and cycle.started_at
            else 0.0
        )
        record_workflow_run(final_status, duration)
        if final_status == "FAILED":
            record_safety_issue("cycle_failed")
        return {"cycle_id": cycle_id, "status": final_status}
    finally:
        session.close()


@activity.defn
@track_activity("record_pair_result")
async def record_pair_result(
    cycle_id: str | None,
    symbol: str,
    pair_status: str,
    decision: str | None = None,
    signal_id: str | None = None,
    execution_result: dict[str, Any] | None = None,
    error: str | None = None,
) -> dict:
    if not cycle_id:
        return {"cycle_id": None, "status": "SKIPPED"}
    session = SessionLocal()
    try:
        record = AutomationRepository(session).upsert_pair_result(
            cycle_id,
            symbol,
            pair_status,
            decision,
            signal_id,
            execution_result,
            error_details=error,
        )
        if record.pair_status == "FAILED":
            record_safety_issue("pair_failed")
        return {"cycle_id": cycle_id, "symbol": symbol, "pair_status": record.pair_status}
    finally:
        session.close()
