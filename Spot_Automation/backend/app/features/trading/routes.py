from datetime import datetime

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.errors import ValidationError
from app.core.pagination import Pagination
from app.core.responses import paginated, success
from app.core.security import UserContext, get_current_user
from app.features.trading import repositories as repo
from app.features.trading.schemas import PairOut
from app.features.trading.services import TradingService
from app.shared.database.session import get_db

router = APIRouter(prefix="/api/v2/trading", tags=["trading"])


def parse_date(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        parsed = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as exc:
        raise ValidationError("Invalid date parameter.") from exc
    return parsed.replace(tzinfo=None) if parsed.tzinfo is None else parsed


@router.get("/dashboard")
def dashboard(user: UserContext = Depends(get_current_user), db: Session = Depends(get_db)):
    return success(TradingService(db).dashboard(user))


@router.get("/pairs")
def pairs(user: UserContext = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = repo.list_pairs(db)
    return success([PairOut.model_validate(row).model_dump(mode="json") for row in rows])


@router.get("/decisions")
def decisions(
    symbol: str | None = None,
    decision: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    pagination: Pagination = Depends(),
    user: UserContext = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows, total = TradingService(db).list_decisions(
        user,
        symbol,
        decision,
        parse_date(start_date),
        parse_date(end_date),
        pagination.offset,
        pagination.limit,
    )
    return paginated(rows, total, pagination.page, pagination.limit)


@router.get("/decisions/{decision_id}")
def decision_detail(
    decision_id: str,
    user: UserContext = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return success(TradingService(db).get_decision(user, decision_id))


@router.get("/executions")
def executions(
    symbol: str | None = None,
    status: str | None = None,
    start_date: str | None = None,
    end_date: str | None = None,
    pagination: Pagination = Depends(),
    user: UserContext = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows, total = TradingService(db).list_executions(
        user,
        symbol,
        status,
        parse_date(start_date),
        parse_date(end_date),
        pagination.offset,
        pagination.limit,
    )
    return paginated(rows, total, pagination.page, pagination.limit)


@router.get("/executions/{execution_id}")
def execution_detail(
    execution_id: str,
    user: UserContext = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return success(TradingService(db).get_execution(user, execution_id))
