import asyncio
import logging

from temporalio.worker import Worker

from app.core.config import get_settings
from app.features.filtering.activities import evaluate_token_activity
from app.features.filtering.workflows import TokenEvaluationWorkflow
from app.features.monitoring.activities import verify_transaction_activity
from app.features.monitoring.workflows import TransactionMonitorWorkflow
from app.features.trading.activities import prepare_execution_activity
from app.features.trading.workflows import TradeExecutionWorkflow
from app.infrastructure.temporal.client import get_client

logging.basicConfig(level=get_settings().log_level)
logger = logging.getLogger(__name__)


async def main() -> None:
    settings = get_settings()
    client = await get_client()
    worker = Worker(
        client,
        task_queue=settings.temporal_task_queue,
        workflows=[TokenEvaluationWorkflow, TradeExecutionWorkflow, TransactionMonitorWorkflow],
        activities=[
            evaluate_token_activity,
            prepare_execution_activity,
            verify_transaction_activity,
        ],
    )
    logger.info("Temporal worker started on %s", settings.temporal_task_queue)
    await worker.run()


if __name__ == "__main__":
    asyncio.run(main())
