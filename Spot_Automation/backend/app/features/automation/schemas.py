from datetime import datetime
from typing import Any

from pydantic import BaseModel, ConfigDict


class AutomationStatusOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    automation_status: str
    started_at: datetime | None = None
    stopped_at: datetime | None = None
    last_cycle_at: datetime | None = None
    next_cycle_at: datetime | None = None
    current_cycle_status: str | None = None


class CycleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    cycle_number: int
    cycle_status: str
    scheduled_at: datetime
    started_at: datetime | None = None
    completed_at: datetime | None = None
    error_details: str | None = None


class CyclePairOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    symbol: str
    pair_status: str
    decision: str | None = None
    signal_id: str | None = None
    execution_result: dict[str, Any] | None = None
    error_details: str | None = None


class CycleDetailOut(CycleOut):
    pair_results: list[CyclePairOut] = []


class MonitoringOut(BaseModel):
    automation_status: str
    last_completed_cycle: CycleOut | None = None
    next_scheduled_cycle: datetime | None = None
    failed_cycles: int
    skipped_cycles: int
    completed_with_errors_cycles: int
    cancelled_cycles: int
