from fastapi import APIRouter, Depends
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.pagination import Pagination
from app.core.responses import paginated, success
from app.core.security import UserContext, require_role
from app.features.admin.schemas import RoleAssignmentRequest
from app.features.admin.services import AdminService
from app.shared.database.session import get_db

router = APIRouter(prefix="/api/v2/admin", tags=["Admin"])


@router.get("/monitoring")
def platform_monitoring(_admin: UserContext = Depends(require_role("ADMIN")), db: Session = Depends(get_db)) -> JSONResponse:
    return success(jsonable_encoder(AdminService(db).platform_monitoring()))


@router.get("/users")
def list_users(search: str | None = None, status: str | None = None, pagination: Pagination = Depends(), _admin: UserContext = Depends(require_role("ADMIN")), db: Session = Depends(get_db)) -> JSONResponse:
    items, total = AdminService(db).list_users(search, status, pagination.offset, pagination.limit)
    return paginated(jsonable_encoder(items), total, pagination.page, pagination.limit)


@router.get("/users/{user_id}")
def get_user(user_id: str, _admin: UserContext = Depends(require_role("ADMIN")), db: Session = Depends(get_db)) -> JSONResponse:
    return success(jsonable_encoder(AdminService(db).get_user_detail(user_id)))


@router.get("/users/{user_id}/access")
def get_user_access(user_id: str, _admin: UserContext = Depends(require_role("ADMIN")), db: Session = Depends(get_db)) -> JSONResponse:
    return success(jsonable_encoder(AdminService(db).get_user_access(user_id)))


@router.patch("/users/{user_id}/role")
def assign_role(user_id: str, payload: RoleAssignmentRequest, admin: UserContext = Depends(require_role("ADMIN")), db: Session = Depends(get_db)) -> JSONResponse:
    return success(jsonable_encoder(AdminService(db).assign_role(admin, user_id, payload)))
