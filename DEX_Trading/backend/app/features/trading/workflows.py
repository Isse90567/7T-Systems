from datetime import timedelta

from temporalio import workflow
from temporalio.common import RetryPolicy

with workflow.unsafe.imports_passed_through():
    from app.features.trading.activities import prepare_execution_activity


@workflow.defn
class TradeExecutionWorkflow:
    @workflow.run
    async def run(self, execution_id: str) -> dict:
        return await workflow.execute_activity(
            prepare_execution_activity,
            execution_id,
            start_to_close_timeout=timedelta(minutes=1),
            retry_policy=RetryPolicy(maximum_attempts=2),
        )
