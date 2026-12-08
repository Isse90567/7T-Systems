from fastapi import APIRouter, Depends, Request
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.responses import success
from app.core.security import UserContext, get_current_user
from app.features.authentication.services import AuthenticationService
from app.infrastructure.core_services.client import CoreServicesClient
from app.shared.database.session import get_db

router = APIRouter(prefix="/api/v2/authorization", tags=["Authorization"])


def _token(request: Request) -> str:
    return request.headers.get("authorization", "").removeprefix("Bearer ").strip()


@router.get("/me")
def get_me(request: Request, user: UserContext = Depends(get_current_user)) -> JSONResponse:
    r = CoreServicesClient().get("/api/v2/authorization/me", token=_token(request))
    return JSONResponse(status_code=r.status_code, content=r.json())


@router.get("/me/trading-eligibility")
def get_trading_eligibility(
    request: Request,
    user: UserContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JSONResponse:
    # Product-specific checks (exchange connection + balance) stay local; identity/subscription come from core.
    data = AuthenticationService(db).get_trading_eligibility(user, token=_token(request))
    return success(jsonable_encoder(data))
