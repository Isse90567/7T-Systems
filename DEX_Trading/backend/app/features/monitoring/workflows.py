from datetime import timedelta

from temporalio import workflow
from temporalio.common import RetryPolicy

with workflow.unsafe.imports_passed_through():
    from app.features.monitoring.activities import verify_transaction_activity


@workflow.defn
class TransactionMonitorWorkflow:
    @workflow.run
    async def run(self, payload: dict) -> dict:
        interval = 5
        deadline = workflow.now() + timedelta(seconds=900)
        while workflow.now() < deadline:
            result = await workflow.execute_activity(
                verify_transaction_activity,
                payload,
                start_to_close_timeout=timedelta(seconds=60),
                retry_policy=RetryPolicy(maximum_attempts=3),
            )
            if result.get("status") in {"SUCCESS", "FAILED"}:
                return result
            await workflow.sleep(interval)
            interval = min(interval * 2, 30)
        return {"status": "TIMEOUT", "signature": payload.get("signature")}
