from datetime import timedelta
from typing import Any

from temporalio import workflow
from temporalio.common import RetryPolicy

with workflow.unsafe.imports_passed_through():
    from app.features.notifications.activities import create_notification
    from app.features.trading.activities.final_decision import finalize_trade_decisions
    from app.features.trading.activities.market_analysis import analyze_market
    from app.features.trading.activities.market_data import fetch_market_data
    from app.features.trading.activities.position_lifecycle import place_protective_orders
    from app.features.trading.activities.system_activities import (
        create_cycle,
        record_pair_result,
        update_cycle_status,
    )
    from app.features.trading.activities.trade_decision import decide_trade
    from app.features.trading.activities.trade_execution import execute_trade
    from app.features.trading.workflows.inputs import PairResult, TradingWorkflowInput
    from app.features.trading.workflows.position_workflow import (
        PositionLifecycleWorkflow,
        PositionWorkflowInput,
        position_workflow_id,
    )

SYMBOLS = (
    "BTCUSDT",
    "ETHUSDT",
    "BNBUSDT",
    "SOLUSDT",
    "XRPUSDT",
    "HYPEUSDT",
    "LINKUSDT",
    "LTCUSDT",
    "TRXUSDT",
)
RETRY = RetryPolicy(maximum_attempts=3, initial_interval=timedelta(seconds=2))
TIMEOUT = timedelta(minutes=5)


def _refs(data: TradingWorkflowInput) -> dict[str, str]:
    refs: dict[str, str] = {}
    if data.connection_ref is not None:
        refs["connection_ref"] = data.connection_ref
    if data.config_ref is not None:
        refs["config_ref"] = data.config_ref
    return refs


def _rank(decision: dict[str, Any]) -> int:
    rank = decision.get("rank")
    return rank if isinstance(rank, int) else 1_000_000


@workflow.defn
class TradingWorkflow:
    def __init__(self) -> None:
        self._stop_requested = False

    @workflow.signal
    def request_stop(self) -> None:
        self._stop_requested = True

    @staticmethod
    async def _execute(activity: Any, payload: Any, *, as_args: bool = False) -> Any:
        if as_args:
            return await workflow.execute_activity(
                activity, args=payload, start_to_close_timeout=TIMEOUT, retry_policy=RETRY
            )
        return await workflow.execute_activity(
            activity, payload, start_to_close_timeout=TIMEOUT, retry_policy=RETRY
        )

    async def _notify(
        self, user_id: str, related_id: Any, title: str, message: str, priority: str
    ) -> None:
        try:
            await self._execute(
                create_notification,
                {
                    "user_id": user_id,
                    "notification_type": "TRADING" if priority == "HIGH" else "AUTOMATION",
                    "related_id": related_id,
                    "title": title,
                    "message": message,
                    "priority": priority,
                },
            )
        except Exception:
            pass

    @staticmethod
    def _match(results: list[PairResult], decision: dict[str, Any]) -> PairResult | None:
        symbol = decision.get("symbol")
        if symbol:
            for result in results:
                if result.symbol == symbol:
                    return result
        signal_id = decision.get("strategy_signal_id") or decision.get("signal_id")
        if signal_id:
            for result in results:
                if result.signal_id == signal_id:
                    return result
        return None

    @workflow.run
    async def run(self, data: TradingWorkflowInput) -> list[PairResult]:
        info = workflow.info()
        cycle = await self._execute(
            create_cycle,
            [
                data.user_id,
                info.start_time.isoformat(),
                info.workflow_id,
                info.run_id,
            ],
            as_args=True,
        )
        cycle_id = cycle.get("cycle_id") if cycle else None
        symbols = tuple(data.symbols) if data.symbols else SYMBOLS
        results: list[PairResult] = []
        qualifications: list[dict[str, Any]] = []
        refs = _refs(data)
        try:
            for index, symbol in enumerate(symbols):
                if self._stop_requested:
                    for remaining in symbols[index:]:
                        result = PairResult(
                            symbol=remaining,
                            status="SKIPPED",
                            pair_status="SKIPPED",
                            error="Stopped by trader.",
                        )
                        results.append(result)
                        await self._execute(
                            record_pair_result,
                            [
                                cycle_id,
                                remaining,
                                "SKIPPED",
                                None,
                                None,
                                None,
                                "Stopped by trader.",
                            ],
                            as_args=True,
                        )
                    break
                result = PairResult(symbol=symbol, status="COMPLETED", pair_status="COMPLETED")
                try:
                    market = await self._execute(
                        fetch_market_data,
                        {"user_id": data.user_id, "symbol": symbol, "run_id": info.run_id},
                    )
                    if not market.get("data_ready"):
                        raise RuntimeError(market.get("error") or "Market data is not ready.")
                    analysis = await self._execute(
                        analyze_market,
                        {
                            "user_id": data.user_id,
                            "run_id": info.run_id,
                            "symbol": symbol,
                            "candles_ref": market["candles_ref"],
                        },
                    )
                    if not analysis.get("data_ready"):
                        raise RuntimeError(analysis.get("error") or "Market analysis is not ready.")
                    decision = await self._execute(
                        decide_trade,
                        {
                            "user_id": data.user_id,
                            "run_id": info.run_id,
                            "symbol": symbol,
                            "analysis": analysis["analysis"],
                            "candles_ref": analysis["candles_ref"],
                            **refs,
                        },
                    )
                    result.decision = decision.get("decision")
                    result.qualification_decision = result.decision
                    result.signal_id = decision.get("signal_id")
                    if result.decision == "QUALIFIED":
                        qualifications.append(dict(decision))
                except Exception as exc:
                    result.status = "FAILED"
                    result.pair_status = "FAILED"
                    result.error = str(exc)
                results.append(result)
                await self._execute(
                    record_pair_result,
                    [
                        cycle_id,
                        symbol,
                        result.pair_status,
                        result.qualification_decision,
                        result.signal_id,
                        None,
                        result.error,
                    ],
                    as_args=True,
                )

            if qualifications:
                final = await self._execute(
                    finalize_trade_decisions,
                    {
                        "user_id": data.user_id,
                        "run_id": info.run_id,
                        "cycle_id": cycle_id,
                        "qualifications": qualifications,
                        **refs,
                    },
                )
                final_decisions = final.get("decisions", []) if final else []
                for decision in final_decisions:
                    pair = self._match(results, decision)
                    if pair is not None:
                        pair.final_decision = decision.get("decision")
                        pair.final_decision_id = decision.get("decision_id")
                        pair.rank = decision.get("rank")
                buys = [
                    decision for decision in final_decisions if decision.get("decision") == "BUY"
                ]
                buys.sort(key=_rank)
                for decision in buys:
                    if self._stop_requested:
                        break
                    pair = self._match(results, decision)
                    symbol = decision.get("symbol") or (pair.symbol if pair else "")
                    try:
                        execution = await self._execute(
                            execute_trade,
                            {
                                "user_id": data.user_id,
                                "symbol": symbol,
                                "decision": decision,
                                "decision_id": decision.get("decision_id"),
                                **refs,
                            },
                        )
                        if pair is not None:
                            pair.execution_result = execution
                        await self._notify(
                            data.user_id,
                            execution.get("order_id") or decision.get("decision_id"),
                            "Trade execution",
                            f"{symbol} execution: {execution.get('status')}.",
                            "HIGH",
                        )
                        position_id = execution.get("position_id")
                        if position_id:
                            protection = await self._execute(
                                place_protective_orders,
                                {
                                    "user_id": data.user_id,
                                    "position_id": position_id,
                                    "symbol": symbol,
                                    "execution_id": execution.get("execution_id")
                                    or decision.get("execution_id"),
                                    "filled_quantity": execution.get("filled_quantity"),
                                    "average_price": execution.get("average_price"),
                                    "stop_loss": execution.get("stop_loss"),
                                    "take_profit": execution.get("take_profit"),
                                    "client_order_id": execution.get("client_order_id"),
                                    "rule_version": execution.get("execution_rule_version"),
                                    "strategy_reference": execution.get("strategy_reference"),
                                    **refs,
                                },
                            )
                            if pair is not None:
                                pair.protection_result = protection
                            child_input = PositionWorkflowInput(
                                user_id=data.user_id,
                                position_id=position_id,
                                symbol=symbol,
                                filled_quantity=execution.get("filled_quantity"),
                                average_price=execution.get("average_price"),
                                stop_loss=execution.get("stop_loss"),
                                take_profit=execution.get("take_profit"),
                                execution_id=execution.get("execution_id")
                                or decision.get("execution_id"),
                                client_order_id=execution.get("client_order_id"),
                                rule_version=execution.get("execution_rule_version"),
                                monitoring_interval_seconds=data.monitoring_interval_seconds,
                            )
                            await workflow.start_child_workflow(
                                PositionLifecycleWorkflow.run,
                                child_input,
                                id=position_workflow_id(data.user_id, position_id),
                                task_queue=workflow.info().task_queue,
                            )
                    except Exception as exc:
                        if pair is not None:
                            pair.status = "FAILED"
                            pair.pair_status = "FAILED"
                            pair.error = str(exc)
                        else:
                            results.append(
                                PairResult(
                                    symbol=symbol,
                                    status="FAILED",
                                    pair_status="FAILED",
                                    error=str(exc),
                                )
                            )
        finally:
            if cycle_id:
                failed = [result for result in results if result.status == "FAILED"]
                skipped = any(result.status == "SKIPPED" for result in results)
                if self._stop_requested:
                    status = "CANCELLED"
                elif failed and len(failed) == len(results) and not skipped:
                    status = "FAILED"
                elif failed:
                    status = "COMPLETED_WITH_ERRORS"
                else:
                    status = "COMPLETED"
                error = "; ".join(result.error for result in failed if result.error)[:2000] or None
                await self._execute(update_cycle_status, [cycle_id, status, error], as_args=True)
                await self._notify(
                    data.user_id,
                    cycle_id,
                    "Trading cycle",
                    f"Trading cycle {status}.",
                    "MEDIUM",
                )
        return results
