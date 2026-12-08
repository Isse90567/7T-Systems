from datetime import datetime
from decimal import Decimal, InvalidOperation
from typing import Any

from sqlalchemy import func, select, true
from sqlalchemy.orm import Session

from app.features.trading.models import (
    MarketAnalysisResult,
    OpenPosition,
    PositionExit,
    TradeExecution,
    TradeOrder,
    TradingDecisionModel,
    TradingPair,
    WorkflowRun,
)

EXPOSED_POSITION_STATUSES = (
    "OPEN",
    "PARTIALLY_CLOSED",
    "CLOSING",
    "RECONCILIATION_REQUIRED",
)
def _decimal_value(value: Any) -> Decimal | None:
    if value is None or isinstance(value, bool) or value == "":
        return None
    try:
        parsed = Decimal(str(value))
    except (InvalidOperation, TypeError, ValueError):
        return None
    return parsed if parsed.is_finite() else None


def _mapped_values(model: Any, payload: dict[str, Any]) -> dict[str, Any]:
    columns = {column.name for column in model.__table__.columns}
    return {key: value for key, value in payload.items() if key in columns}


def list_pairs(db: Session) -> list[TradingPair]:
    return list(db.scalars(select(TradingPair).order_by(TradingPair.symbol)).all())


def create_workflow_run(
    db: Session, user_id: str, symbol: str, run_id: str | None = None
) -> WorkflowRun:
    if run_id and (existing := db.get(WorkflowRun, run_id)) is not None:
        return existing
    run = WorkflowRun(id=run_id, user_id=user_id, symbol=symbol, workflow_status="RUNNING")
    db.add(run)
    db.commit()
    db.refresh(run)
    return run


def complete_workflow_run(db: Session, run_id: str, status: str, error: str | None = None) -> None:
    run = db.get(WorkflowRun, run_id)
    if run is None:
        return
    run.workflow_status = status
    run.completed_at = datetime.utcnow()
    run.error_details = error
    db.commit()


def save_analysis(
    db: Session, run_id: str, symbol: str, timeframe: str, values: dict[str, Any]
) -> None:
    record = db.scalar(
        select(MarketAnalysisResult).where(
            MarketAnalysisResult.workflow_run_id == run_id,
            MarketAnalysisResult.symbol == symbol,
            MarketAnalysisResult.timeframe == timeframe,
        )
    )
    if record is None:
        record = MarketAnalysisResult(
            workflow_run_id=run_id, symbol=symbol, timeframe=timeframe
        )
        db.add(record)
    record.ema_9 = Decimal(str(values["ema_9"])) if values.get("ema_9") is not None else None
    record.ema_21 = Decimal(str(values["ema_21"])) if values.get("ema_21") is not None else None
    record.rsi_14 = Decimal(str(values["rsi_14"])) if values.get("rsi_14") is not None else None
    record.market_structure = values.get("market_structure")
    record.support_zone = values.get("support_zone")
    record.resistance_zones = values.get("resistance_zones")
    record.reversal_pattern = values.get("reversal_pattern")
    record.analysis_score = values.get("analysis_score")
    record.data_quality_status = values.get("data_quality_status")
    record.decision_inputs = values.get("decision_inputs")
    db.commit()


def save_decision(
    db: Session, run_id: str, user_id: str, decision: dict[str, Any]
) -> TradingDecisionModel:
    existing = db.scalar(
        select(TradingDecisionModel).where(TradingDecisionModel.signal_id == decision["signal_id"])
    )
    if existing is not None:
        return existing
    decision_stage = decision.get("decision_stage")
    if not decision_stage:
        decision_stage = (
            "STRATEGY" if decision["decision"] in ("QUALIFIED", "NOT_QUALIFIED") else "FINAL"
        )
    record = TradingDecisionModel(
        user_id=user_id,
        workflow_run_id=run_id,
        symbol=decision["symbol"],
        decision_type=decision["decision"],
        entry_price=_decimal_value(decision.get("entry_price")),
        stop_loss=_decimal_value(decision.get("stop_loss")),
        take_profit=_decimal_value(decision.get("take_profit")),
        risk_reward=_decimal_value(decision.get("risk_reward")),
        rejection_reason=decision.get("rejection_reason"),
        failed_condition=decision.get("failed_condition"),
        signal_id=decision["signal_id"],
        decision_stage=str(decision_stage),
        rank=int(decision["rank"]) if decision.get("rank") is not None else None,
        strategy_signal_id=decision.get("strategy_signal_id"),
        strategy_decision_id=decision.get("strategy_decision_id"),
        approved_quantity=_decimal_value(decision.get("approved_quantity")),
        allocated_capital=_decimal_value(decision.get("allocated_capital")),
        risk_amount=_decimal_value(decision.get("risk_amount")),
        estimated_fees=_decimal_value(decision.get("estimated_fees")),
        failed_conditions=decision.get("failed_conditions"),
        validation_results=decision.get("validation_results"),
        decision_inputs=decision.get("decision_inputs"),
        rule_version=decision.get("rule_version"),
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def get_decision(db: Session, decision_id: str) -> TradingDecisionModel | None:
    return db.get(TradingDecisionModel, decision_id)


def list_decisions(
    db: Session,
    user_id: str | None,
    symbol: str | None,
    decision_type: str | None,
    start_date: datetime | None,
    end_date: datetime | None,
    offset: int,
    limit: int,
) -> tuple[list[TradingDecisionModel], int]:
    query = select(TradingDecisionModel)
    count_query = select(func.count()).select_from(TradingDecisionModel)
    for condition in (
        TradingDecisionModel.user_id == user_id if user_id else None,
        TradingDecisionModel.symbol == symbol if symbol else None,
        TradingDecisionModel.decision_type == decision_type if decision_type else None,
        TradingDecisionModel.decision_timestamp >= start_date if start_date else None,
        TradingDecisionModel.decision_timestamp <= end_date if end_date else None,
    ):
        if condition is not None:
            query = query.where(condition)
            count_query = count_query.where(condition)
    total = int(db.scalar(count_query) or 0)
    rows: list[TradingDecisionModel] = list(
        db.scalars(
            query.order_by(TradingDecisionModel.decision_timestamp.desc())
            .offset(offset)
            .limit(limit)
        ).all()
    )
    return rows, total


def save_execution(db: Session, payload: dict[str, Any]) -> TradeExecution:
    values = _mapped_values(TradeExecution, payload)
    record = db.scalar(
        select(TradeExecution).where(TradeExecution.decision_id == payload["decision_id"])
    )
    if record is None:
        record = TradeExecution(**values)
        db.add(record)
    else:
        for key, value in values.items():
            if key != "id":
                setattr(record, key, value)
    db.commit()
    db.refresh(record)
    return record


def update_execution(
    db: Session, execution_id: str, values: dict[str, Any]
) -> TradeExecution | None:
    record = db.get(TradeExecution, execution_id)
    if record is None:
        return None
    for key, value in values.items():
        setattr(record, key, value)
    db.commit()
    db.refresh(record)
    return record


def get_execution(db: Session, execution_id: str) -> TradeExecution | None:
    return db.get(TradeExecution, execution_id)


def list_executions(
    db: Session,
    user_id: str | None,
    symbol: str | None,
    status: str | None,
    start_date: datetime | None,
    end_date: datetime | None,
    offset: int,
    limit: int,
) -> tuple[list[TradeExecution], int]:
    query = select(TradeExecution)
    count_query = select(func.count()).select_from(TradeExecution)
    for condition in (
        TradeExecution.user_id == user_id if user_id else None,
        TradeExecution.symbol == symbol if symbol else None,
        TradeExecution.execution_status == status if status else None,
        TradeExecution.executed_at >= start_date if start_date else None,
        TradeExecution.executed_at <= end_date if end_date else None,
    ):
        if condition is not None:
            query = query.where(condition)
            count_query = count_query.where(condition)
    total = int(db.scalar(count_query) or 0)
    rows: list[TradeExecution] = list(
        db.scalars(
            query.order_by(TradeExecution.created_at.desc()).offset(offset).limit(limit)
        ).all()
    )
    return rows, total


def save_order(db: Session, payload: dict[str, Any]) -> TradeOrder:
    values = _mapped_values(TradeOrder, payload)
    record = db.scalar(select(TradeOrder).where(TradeOrder.execution_id == payload["execution_id"]))
    if record is None:
        record = TradeOrder(**values)
        db.add(record)
    else:
        for key, value in values.items():
            if key != "id":
                setattr(record, key, value)
    db.commit()
    db.refresh(record)
    return record


def save_position(db: Session, payload: dict[str, Any]) -> OpenPosition:
    values = _mapped_values(OpenPosition, payload)
    record = db.scalar(
        select(OpenPosition).where(OpenPosition.execution_id == payload["execution_id"])
    )
    if record is None:
        record = OpenPosition(**values)
        db.add(record)
    else:
        for key, value in values.items():
            if key != "id":
                setattr(record, key, value)
    db.commit()
    db.refresh(record)
    return record


def list_open_positions(db: Session, user_id: str | None = None) -> list[OpenPosition]:
    query = select(OpenPosition).where(
        OpenPosition.position_status.in_(EXPOSED_POSITION_STATUSES)
    )
    if user_id:
        query = query.where(OpenPosition.user_id == user_id)
    return list(db.scalars(query.order_by(OpenPosition.opened_at.desc())).all())


def get_position(db: Session, position_id: str) -> OpenPosition | None:
    return db.get(OpenPosition, position_id)


def update_position(
    db: Session, position_id: str, values: dict[str, Any]
) -> OpenPosition | None:
    record = db.get(OpenPosition, position_id)
    if record is None:
        return None
    for key, value in _mapped_values(OpenPosition, values).items():
        if key != "id":
            setattr(record, key, value)
    db.commit()
    db.refresh(record)
    return record


def save_exit(db: Session, payload: dict[str, Any]) -> PositionExit:
    values = _mapped_values(PositionExit, payload)
    record = None
    if values.get("client_order_id"):
        record = db.scalar(
            select(PositionExit).where(
                PositionExit.client_order_id == values["client_order_id"]
            )
        )
    if record is None and values.get("id"):
        record = db.get(PositionExit, values["id"])
    if record is None:
        record = PositionExit(**values)
        db.add(record)
    else:
        for key, value in values.items():
            if key != "id":
                setattr(record, key, value)
    db.commit()
    db.refresh(record)
    return record


def list_exits(
    db: Session, user_id: str | None = None, position_id: str | None = None
) -> list[PositionExit]:
    query = select(PositionExit)
    if user_id:
        query = query.where(PositionExit.user_id == user_id)
    if position_id:
        query = query.where(PositionExit.position_id == position_id)
    return list(db.scalars(query.order_by(PositionExit.created_at.desc())).all())


def dashboard_counts(db: Session, user_id: str | None) -> dict[str, int]:
    decision_filter = TradingDecisionModel.user_id == user_id if user_id else true()
    execution_filter = TradeExecution.user_id == user_id if user_id else true()
    position_filter = OpenPosition.user_id == user_id if user_id else true()
    return {
        "total_decisions": int(
            db.execute(
                select(func.count()).select_from(TradingDecisionModel).where(decision_filter)
            ).scalar_one()
        ),
        "total_executions": int(
            db.execute(
                select(func.count()).select_from(TradeExecution).where(execution_filter)
            ).scalar_one()
        ),
        "open_positions": int(
            db.execute(
                select(func.count())
                .select_from(OpenPosition)
                .where(
                    position_filter,
                    OpenPosition.position_status.in_(EXPOSED_POSITION_STATUSES),
                )
            ).scalar_one()
        ),
    }
