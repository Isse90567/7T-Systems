import asyncio

from temporalio.client import Client, TLSConfig
from temporalio.worker import Worker

from app.core.config import get_settings
from app.core.logging import configure_logging
from app.core.metrics import TRADING_QUEUE_BACKLOG, TRADING_WORKER_AVAILABLE
from app.core.observability import configure_sentry
from app.features.notifications.activities import create_notification
from app.features.trading.activities.final_decision import finalize_trade_decisions
from app.features.trading.activities.market_analysis import analyze_market
from app.features.trading.activities.market_data import fetch_market_data
from app.features.trading.activities.position_lifecycle import (
    close_position,
    place_protective_orders,
    reconcile_position,
)
from app.features.trading.activities.system_activities import (
    create_cycle,
    record_pair_result,
    update_cycle_status,
)
from app.features.trading.activities.trade_decision import decide_trade
from app.features.trading.activities.trade_execution import execute_trade
from app.features.trading.workflows.position_workflow import PositionLifecycleWorkflow
from app.features.trading.workflows.trading_workflow import TradingWorkflow


async def main() -> None:
    settings = get_settings()
    configure_logging(settings.log_level, settings.log_json)
    configure_sentry(settings)
    tls = TLSConfig() if (settings.temporal_tls or settings.temporal_api_key) else None
    kwargs = {"namespace": settings.temporal_namespace, "tls": tls}
    if settings.temporal_api_key:
        kwargs["api_key"] = settings.temporal_api_key
    client = await Client.connect(settings.temporal_address, **kwargs)
    worker = Worker(
        client,
        task_queue=settings.temporal_task_queue,
        workflows=[TradingWorkflow, PositionLifecycleWorkflow],
        activities=[
            fetch_market_data,
            analyze_market,
            decide_trade,
            finalize_trade_decisions,
            execute_trade,
            create_cycle,
            update_cycle_status,
            record_pair_result,
            create_notification,
            place_protective_orders,
            reconcile_position,
            close_position,
        ],
    )
    TRADING_WORKER_AVAILABLE.set(1)
    try:
        try:
            backlog = await client.count_workflows(
                f"TaskQueue = '{settings.temporal_task_queue}' AND ExecutionStatus = 'RUNNING'"
            )
            TRADING_QUEUE_BACKLOG.set(backlog.count)
        except Exception:
            pass
        async with worker:
            await asyncio.Future()
    finally:
        TRADING_WORKER_AVAILABLE.set(0)
        TRADING_QUEUE_BACKLOG.set(0)


if __name__ == "__main__":
    asyncio.run(main())
