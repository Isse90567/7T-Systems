from datetime import UTC, datetime

from temporalio import activity

from app.features.trading import repositories as repo
from app.features.trading.services import readiness
from app.shared.database.session import SessionLocal


@activity.defn
async def prepare_execution_activity(execution_id: str) -> dict:
    with SessionLocal() as db:
        execution = repo.get_execution(db, execution_id)
        if execution is None:
            return {"status": "MISSING"}
        if execution.status not in {"PENDING", "AWAITING_APPROVAL"}:
            return {"status": execution.status}
        account = repo.get_account(db, execution.user_id)
        ready = readiness(account)
        if not ready.ready:
            repo.update_execution(
                db,
                execution,
                {
                    "status": "FAILED",
                    "failure_reason": "; ".join(ready.reasons)[:1000],
                    "completed_at": datetime.now(UTC),
                },
            )
            return {"status": "FAILED", "reasons": ready.reasons}
        repo.update_execution(db, execution, {"status": "AWAITING_APPROVAL"})
        return {"status": "AWAITING_APPROVAL"}
