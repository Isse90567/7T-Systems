from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.core.pagination import Pagination
from app.core.responses import paginated, success
from app.core.security import UserContext, get_current_user
from app.features.automation.schemas import CycleDetailOut, CycleOut, CyclePairOut, MonitoringOut
from app.features.automation.services import AutomationService
from app.shared.database.session import get_db

router = APIRouter(prefix="/api/v2/automation", tags=["automation"])


@router.post("/start")
async def start(user: UserContext = Depends(get_current_user), db: Session = Depends(get_db)):
    return success(await AutomationService(db).start(user))


@router.post("/stop")
async def stop(user: UserContext = Depends(get_current_user), db: Session = Depends(get_db)):
    return success(await AutomationService(db).stop(user))


@router.get("/status")
def status(user: UserContext = Depends(get_current_user), db: Session = Depends(get_db)):
    return success(AutomationService(db).status(user.user_id))


@router.get("/cycles")
def cycles(
    pagination: Pagination = Depends(),
    user: UserContext = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows, total = AutomationService(db).list_cycles(
        user.user_id, pagination.offset, pagination.limit
    )
    data = [CycleOut.model_validate(row).model_dump(mode="json") for row in rows]
    return paginated(data, total, pagination.page, pagination.limit)


@router.get("/cycles/{cycle_id}")
def cycle_detail(
    cycle_id: str,
    user: UserContext = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    service = AutomationService(db)
    cycle = service.get_cycle(user, cycle_id)
    detail = CycleDetailOut.model_validate(cycle)
    detail.pair_results = [
        CyclePairOut.model_validate(pair) for pair in service.list_pair_results(cycle_id)
    ]
    return success(detail.model_dump(mode="json"))


@router.get("/monitoring")
def monitoring(user: UserContext = Depends(get_current_user), db: Session = Depends(get_db)):
    data = AutomationService(db).monitoring(user.user_id)
    data["last_completed_cycle"] = (
        CycleOut.model_validate(data["last_completed_cycle"]).model_dump(mode="json")
        if data["last_completed_cycle"]
        else None
    )
    return success(MonitoringOut.model_validate(data).model_dump(mode="json"))
