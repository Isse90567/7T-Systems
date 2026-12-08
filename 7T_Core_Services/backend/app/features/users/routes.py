from fastapi import APIRouter, Depends
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.pagination import Pagination
from app.core.responses import paginated, success
from app.core.security import UserContext, get_current_user, require_role
from app.features.users.schemas import (
    AccountStatusUpdateRequest,
    PreferencesUpdateRequest,
    ProfileUpdateRequest,
)
from app.features.users.services import UserService
from app.shared.database.session import get_db

router = APIRouter(prefix="/api/v2/users", tags=["Users"])


@router.get("/me/profile")
def get_my_profile(
    user: UserContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JSONResponse:
    return success(jsonable_encoder(UserService(db).get_profile(user.user_id)))


@router.patch("/me/profile")
def update_my_profile(
    payload: ProfileUpdateRequest,
    user: UserContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JSONResponse:
    return success(jsonable_encoder(UserService(db).update_profile(user.user_id, payload)))


@router.get("/me/account")
def get_my_account(
    user: UserContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JSONResponse:
    return success(jsonable_encoder(UserService(db).get_account(user.user_id)))


@router.get("/me/preferences")
def get_my_preferences(
    user: UserContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JSONResponse:
    return success(jsonable_encoder(UserService(db).get_preferences(user.user_id)))


@router.patch("/me/preferences")
def update_my_preferences(
    payload: PreferencesUpdateRequest,
    user: UserContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JSONResponse:
    return success(jsonable_encoder(UserService(db).update_preferences(user.user_id, payload)))


@router.get("")
def list_users(
    search: str | None = None,
    status: str | None = None,
    pagination: Pagination = Depends(),
    admin: UserContext = Depends(require_role("ADMIN")),
    db: Session = Depends(get_db),
) -> JSONResponse:
    items, total = UserService(db).list_users(search, status, pagination.offset, pagination.limit)
    return paginated(jsonable_encoder(items), total, pagination.page, pagination.limit)


@router.get("/{user_id}")
def get_user(
    user_id: str,
    admin: UserContext = Depends(require_role("ADMIN")),
    db: Session = Depends(get_db),
) -> JSONResponse:
    return success(jsonable_encoder(UserService(db).get_user_detail(user_id)))


@router.patch("/{user_id}/status")
def update_user_status(
    user_id: str,
    payload: AccountStatusUpdateRequest,
    admin: UserContext = Depends(require_role("ADMIN")),
    db: Session = Depends(get_db),
) -> JSONResponse:
    data = UserService(db).set_account_status(admin, user_id, payload)
    return success(jsonable_encoder(data))


@router.delete("/{user_id}")
def delete_user(
    user_id: str,
    admin: UserContext = Depends(require_role("ADMIN")),
    db: Session = Depends(get_db),
) -> JSONResponse:
    data = UserService(db).delete_user(admin, user_id)
    return success(jsonable_encoder(data))
