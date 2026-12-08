from dataclasses import dataclass
from datetime import timedelta

from temporalio import workflow
from temporalio.common import RetryPolicy

with workflow.unsafe.imports_passed_through():
    from app.features.trading.activities.position_lifecycle import (
        close_position,
        place_protective_orders,
        reconcile_position,
    )

RETRY = RetryPolicy(maximum_attempts=3, initial_interval=timedelta(seconds=2))
TIMEOUT = timedelta(minutes=5)
TERMINAL_STATUSES = {"CLOSED", "RECONCILIATION_REQUIRED"}
CLOSE_STATUSES = {"CLOSED", "PARTIALLY_CLOSED", "SKIPPED_LIVE_DISABLED", "RECONCILIATION_REQUIRED"}


@dataclass
class PositionWorkflowInput:
    user_id: str
    position_id: str
    symbol: str
    filled_quantity: float | str | None = None
    average_price: float | str | None = None
    stop_loss: float | str | None = None
    take_profit: float | str | None = None
    execution_id: str | None = None
    client_order_id: str | None = None
    rule_version: str | None = None
    monitoring_interval_seconds: int = 60


def position_workflow_id(user_id: str, position_id: str) -> str:
    return f"position-{user_id}-{position_id}"


@workflow.defn
class PositionLifecycleWorkflow:
    def __init__(self) -> None:
        self._stop_requested = False

    @workflow.signal
    def request_stop(self) -> None:
        self._stop_requested = True

    @workflow.run
    async def run(self, data: PositionWorkflowInput) -> dict:
        handoff = {
            "user_id": data.user_id,
            "position_id": data.position_id,
            "symbol": data.symbol,
            "filled_quantity": data.filled_quantity,
            "average_price": data.average_price,
            "stop_loss": data.stop_loss,
            "take_profit": data.take_profit,
            "execution_id": data.execution_id,
            "client_order_id": data.client_order_id,
            "rule_version": data.rule_version,
        }
        protection = await workflow.execute_activity(
            place_protective_orders,
            handoff,
            start_to_close_timeout=TIMEOUT,
            retry_policy=RETRY,
        )
        reconcile_result: dict = {}
        close_result: dict | None = None
        while True:
            reconcile_result = await workflow.execute_activity(
                reconcile_position,
                handoff,
                start_to_close_timeout=TIMEOUT,
                retry_policy=RETRY,
            )
            if reconcile_result["status"] in TERMINAL_STATUSES:
                break
            if self._stop_requested and close_result is None:
                close_result = await workflow.execute_activity(
                    close_position,
                    handoff,
                    start_to_close_timeout=TIMEOUT,
                    retry_policy=RETRY,
                )
                if close_result is not None and close_result["status"] in CLOSE_STATUSES:
                    break
            try:
                await workflow.wait_condition(
                    lambda: self._stop_requested,
                    timeout=timedelta(seconds=data.monitoring_interval_seconds),
                )
            except TimeoutError:
                pass
        return {
            "position_id": data.position_id,
            "status": reconcile_result["status"],
            "protection": protection,
            "close": close_result,
        }
