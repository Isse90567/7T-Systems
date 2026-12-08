import asyncio
from datetime import UTC, datetime
from types import SimpleNamespace
from typing import Any

import pytest

from app.core import metrics as metrics_module
from app.features.trading.workflows import trading_workflow as workflow_module
from app.features.trading.workflows.inputs import TradingWorkflowInput
from app.features.trading.workflows.trading_workflow import TradingWorkflow


def _info() -> SimpleNamespace:
    return SimpleNamespace(
        start_time=datetime(2026, 1, 1, tzinfo=UTC),
        workflow_id="wf-1",
        run_id="run-1",
        task_queue="queue-1",
    )


def _qualification(symbol: str, rank: int) -> dict[str, Any]:
    return {
        "symbol": symbol,
        "decision": "QUALIFIED",
        "decision_id": f"stage3-{symbol}",
        "signal_id": f"signal-{symbol}",
        "strategy_rule_version": "strategy-v2",
        "planned_entry_price": 100.0 + rank,
    }


def _final(symbol: str, rank: int, decision: str = "BUY") -> dict[str, Any]:
    return {
        "symbol": symbol,
        "decision": decision,
        "decision_stage": "FINAL",
        "decision_id": f"final-{symbol}",
        "signal_id": f"signal-{symbol}",
        "rank": rank,
        "approved_quantity": 1.0,
    }


def _harness(
    monkeypatch: pytest.MonkeyPatch,
    finals: list[dict[str, Any]],
    executions: dict[str, dict[str, Any]],
) -> tuple[list[tuple[str, Any]], list[dict[str, Any]]]:
    calls: list[tuple[str, Any]] = []
    children: list[dict[str, Any]] = []
    monkeypatch.setattr(workflow_module.workflow, "info", _info)

    async def execute_activity(activity: Any, *args: Any, **kwargs: Any) -> Any:
        name = getattr(activity, "__name__", str(activity))
        values = kwargs["args"] if "args" in kwargs else args[0]
        calls.append((name, values))
        if name == "create_cycle":
            return {"cycle_id": "cycle-1"}
        if name == "fetch_market_data":
            return {"data_ready": True, "candles_ref": "ref"}
        if name == "analyze_market":
            return {"data_ready": True, "analysis": {}, "candles_ref": "ref"}
        if name == "decide_trade":
            return _qualification(values["symbol"], values["symbol"].startswith("B"))
        if name == "finalize_trade_decisions":
            return {"decisions": finals, "buy_count": len(finals), "no_trade_count": 0}
        if name == "execute_trade":
            return executions[values["decision"]["signal_id"]]
        if name == "place_protective_orders":
            return {"status": "PLACED"}
        return {}

    async def start_child_workflow(run: Any, input_data: Any, **kwargs: Any) -> object:
        children.append({"run": run, "input": input_data, **kwargs})
        return object()

    monkeypatch.setattr(workflow_module.workflow, "execute_activity", execute_activity)
    monkeypatch.setattr(workflow_module.workflow, "start_child_workflow", start_child_workflow)
    return calls, children


def test_final_phase_called_once_with_all_qualifications(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    finals = [_final("BTCUSDT", 2), _final("ETHUSDT", 1)]
    calls, _ = _harness(monkeypatch, finals, {})
    results = asyncio.run(
        TradingWorkflow().run(
            TradingWorkflowInput(user_id="user-1", symbols=("BTCUSDT", "ETHUSDT"))
        )
    )

    final_calls = [values for name, values in calls if name == "finalize_trade_decisions"]
    assert len(final_calls) == 1
    assert final_calls[0]["cycle_id"] == "cycle-1"
    assert final_calls[0]["user_id"] == "user-1"
    assert [item["symbol"] for item in final_calls[0]["qualifications"]] == [
        "BTCUSDT",
        "ETHUSDT",
    ]
    assert [result.qualification_decision for result in results] == ["QUALIFIED"] * 2
    assert [result.final_decision for result in results] == ["BUY"] * 2
    assert [result.rank for result in results] == [2, 1]
    assert [result.final_decision_id for result in results] == [
        "final-BTCUSDT",
        "final-ETHUSDT",
    ]


def test_executions_follow_rank_and_only_positions_get_protection_and_child(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    finals = [_final("BTCUSDT", 2), _final("ETHUSDT", 1)]
    executions: dict[str, dict[str, Any]] = {
        "signal-BTCUSDT": {
            "status": "FILLED",
            "symbol": "BTCUSDT",
            "position_id": None,
            "filled_quantity": 1.0,
        },
        "signal-ETHUSDT": {
            "status": "FILLED",
            "symbol": "ETHUSDT",
            "position_id": "position-1",
            "execution_id": "execution-1",
            "filled_quantity": 2.0,
            "average_price": 101.0,
            "stop_loss": 90.0,
            "take_profit": 120.0,
            "client_order_id": "client-1",
            "execution_rule_version": "execution-v2",
            "strategy_reference": "strategy-v2",
        },
    }
    calls, children = _harness(monkeypatch, finals, executions)
    results = asyncio.run(
        TradingWorkflow().run(
            TradingWorkflowInput(
                user_id="user-1",
                symbols=("BTCUSDT", "ETHUSDT"),
                monitoring_interval_seconds=30,
            )
        )
    )

    executed = [
        values["symbol"] for name, values in calls if name == "execute_trade"
    ]
    assert executed == ["ETHUSDT", "BTCUSDT"]
    protection = [values for name, values in calls if name == "place_protective_orders"]
    assert len(protection) == 1
    assert protection[0]["position_id"] == "position-1"
    assert protection[0]["filled_quantity"] == 2.0
    assert len(children) == 1
    assert children[0]["id"] == workflow_module.position_workflow_id("user-1", "position-1")
    assert children[0]["task_queue"] == "queue-1"
    child_input = children[0]["input"]
    assert child_input.user_id == "user-1"
    assert child_input.position_id == "position-1"
    assert child_input.symbol == "ETHUSDT"
    assert child_input.execution_id == "execution-1"
    assert child_input.filled_quantity == 2.0
    assert child_input.average_price == 101.0
    assert child_input.stop_loss == 90.0
    assert child_input.take_profit == 120.0
    assert child_input.rule_version == "execution-v2"
    assert child_input.monitoring_interval_seconds == 30
    by_symbol = {result.symbol: result for result in results}
    assert by_symbol["ETHUSDT"].protection_result == {"status": "PLACED"}
    assert by_symbol["BTCUSDT"].protection_result is None


def test_live_disabled_execution_starts_no_child(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    executions = {"signal-BTCUSDT": {"status": "SKIPPED_LIVE_DISABLED"}}
    calls, children = _harness(monkeypatch, [_final("BTCUSDT", 1)], executions)
    asyncio.run(
        TradingWorkflow().run(
            TradingWorkflowInput(user_id="user-1", symbols=("BTCUSDT",))
        )
    )
    assert [name for name, _ in calls].count("execute_trade") == 1
    assert "place_protective_orders" not in [name for name, _ in calls]
    assert children == []


def test_worker_registers_all_stage_workflows_and_activities(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    from app.infrastructure.temporal import worker as worker_module

    captured: dict[str, Any] = {}

    class FakeWorker:
        def __init__(self, client: Any, **kwargs: Any) -> None:
            captured.update(kwargs)

        async def __aenter__(self) -> "FakeWorker":
            return self

        async def __aexit__(self, *args: Any) -> bool:
            return False

    class FakeClient:
        @staticmethod
        async def connect(*args: Any, **kwargs: Any) -> object:
            return object()

    def completed_future() -> Any:
        future = asyncio.get_running_loop().create_future()
        future.set_result(None)
        return future

    monkeypatch.setattr(worker_module, "Client", FakeClient)
    monkeypatch.setattr(worker_module, "Worker", FakeWorker)
    monkeypatch.setattr(worker_module.asyncio, "Future", completed_future)
    asyncio.run(worker_module.main())

    assert [item.__name__ for item in captured["workflows"]] == [
        "TradingWorkflow",
        "PositionLifecycleWorkflow",
    ]
    assert [item.__name__ for item in captured["activities"]] == [
        "fetch_market_data",
        "analyze_market",
        "decide_trade",
        "finalize_trade_decisions",
        "execute_trade",
        "create_cycle",
        "update_cycle_status",
        "record_pair_result",
        "create_notification",
        "place_protective_orders",
        "reconcile_position",
        "close_position",
    ]


def test_track_activity_records_success_failure_and_attempts() -> None:
    @metrics_module.track_activity("metric-test")
    async def succeeds() -> str:
        return "ok"

    @metrics_module.track_activity("metric-test")
    async def fails() -> None:
        raise ValueError("boom")

    assert asyncio.run(succeeds()) == "ok"
    with pytest.raises(ValueError):
        asyncio.run(fails())
    assert (
        metrics_module.TRADING_ACTIVITY_RESULTS.labels("metric-test", "SUCCESS")._value.get()
        >= 1
    )
    assert (
        metrics_module.TRADING_ACTIVITY_RESULTS.labels("metric-test", "FAILURE")._value.get()
        >= 1
    )
    assert metrics_module.TRADING_ACTIVITY_ATTEMPTS.labels("metric-test", "1")._value.get() >= 2


def test_trading_metrics_have_unique_prometheus_names() -> None:
    metrics = [
        metrics_module.TRADING_ACTIVITY_RESULTS,
        metrics_module.TRADING_ACTIVITY_ATTEMPTS,
        metrics_module.TRADING_WORKER_AVAILABLE,
        metrics_module.TRADING_QUEUE_BACKLOG,
        metrics_module.TRADING_WORKFLOW_RUNS,
        metrics_module.TRADING_WORKFLOW_DURATION,
        metrics_module.TRADING_STAGE_DURATION,
        metrics_module.TRADING_DECISIONS,
        metrics_module.TRADING_EXECUTIONS,
        metrics_module.TRADING_POSITIONS,
        metrics_module.TRADING_SAFETY_ISSUES,
        metrics_module.TRADING_RECONCILIATIONS,
    ]
    names = [metric._name for metric in metrics]
    assert len(set(names)) == len(names)
    assert all(name.startswith("trading_") for name in names)
