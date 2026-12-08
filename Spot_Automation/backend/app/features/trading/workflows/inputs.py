from dataclasses import dataclass
from typing import Any


@dataclass
class TradingWorkflowInput:
    user_id: str
    symbols: tuple[str, ...] | None = None
    connection_ref: str | None = None
    config_ref: str | None = None
    monitoring_interval_seconds: int = 60


@dataclass
class PairResult:
    symbol: str
    status: str
    decision: str | None = None
    signal_id: str | None = None
    error: str | None = None
    execution_result: dict[str, Any] | None = None
    pair_status: str | None = None
    qualification_decision: str | None = None
    final_decision: str | None = None
    final_decision_id: str | None = None
    rank: int | None = None
    protection_result: dict[str, Any] | None = None
