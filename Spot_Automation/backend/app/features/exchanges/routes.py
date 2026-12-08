from fastapi import APIRouter, Depends
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.pagination import Pagination
from app.core.responses import paginated, success
from app.core.security import UserContext, get_current_user, require_role
from app.features.exchanges.schemas import (
    AccountCreateRequest,
    AccountUpdateRequest,
    CredentialRequest,
    ProviderCreateRequest,
    ProviderStatusRequest,
    ProviderUpdateRequest,
)
from app.features.exchanges.services import ExchangeService
from app.shared.database.session import get_db

router = APIRouter(prefix="/api/v2/exchanges", tags=["Exchanges"])


@router.get("/providers")
def list_providers(db: Session = Depends(get_db)) -> JSONResponse:
    return success(jsonable_encoder(ExchangeService(db).list_providers()))


@router.post("/providers")
def create_provider(
    payload: ProviderCreateRequest,
    admin: UserContext = Depends(require_role("ADMIN")),
    db: Session = Depends(get_db),
) -> JSONResponse:
    return success(jsonable_encoder(ExchangeService(db).create_provider(payload)))


@router.get("/providers/{provider_id}")
def get_provider(provider_id: str, db: Session = Depends(get_db)) -> JSONResponse:
    return success(jsonable_encoder(ExchangeService(db).get_provider(provider_id)))


@router.patch("/providers/{provider_id}")
def update_provider(
    provider_id: str,
    payload: ProviderUpdateRequest,
    admin: UserContext = Depends(require_role("ADMIN")),
    db: Session = Depends(get_db),
) -> JSONResponse:
    return success(jsonable_encoder(ExchangeService(db).update_provider(provider_id, payload)))


@router.patch("/providers/{provider_id}/status")
def set_provider_status(
    provider_id: str,
    payload: ProviderStatusRequest,
    admin: UserContext = Depends(require_role("ADMIN")),
    db: Session = Depends(get_db),
) -> JSONResponse:
    return success(jsonable_encoder(ExchangeService(db).set_provider_status(provider_id, payload)))


@router.post("/accounts")
def create_account(
    payload: AccountCreateRequest,
    user: UserContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JSONResponse:
    return success(jsonable_encoder(ExchangeService(db).create_account(user, payload)))


@router.get("/accounts")
def list_accounts(
    status: str | None = None,
    provider_id: str | None = None,
    pagination: Pagination = Depends(),
    user: UserContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JSONResponse:
    items, total = ExchangeService(db).list_accounts(
        user, status, provider_id, pagination.offset, pagination.limit
    )
    return paginated(jsonable_encoder(items), total, pagination.page, pagination.limit)


@router.get("/accounts/{account_id}")
def get_account(
    account_id: str,
    user: UserContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JSONResponse:
    return success(jsonable_encoder(ExchangeService(db).get_account(user, account_id)))


@router.patch("/accounts/{account_id}")
def update_account(
    account_id: str,
    payload: AccountUpdateRequest,
    user: UserContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JSONResponse:
    return success(jsonable_encoder(ExchangeService(db).update_account(user, account_id, payload)))


@router.delete("/accounts/{account_id}")
def delete_account(
    account_id: str,
    user: UserContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JSONResponse:
    return success(jsonable_encoder(ExchangeService(db).delete_account(user, account_id)))


@router.post("/accounts/{account_id}/credentials")
def save_credentials(
    account_id: str,
    payload: CredentialRequest,
    user: UserContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JSONResponse:
    data = ExchangeService(db).save_credentials(user, account_id, payload)
    return success(jsonable_encoder(data))


@router.get("/accounts/{account_id}/credentials/status")
def get_credential_status(
    account_id: str,
    user: UserContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JSONResponse:
    data = ExchangeService(db).credential_status(user, account_id)
    return success(jsonable_encoder(data))


@router.patch("/accounts/{account_id}/credentials")
def update_credentials(
    account_id: str,
    payload: CredentialRequest,
    user: UserContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JSONResponse:
    data = ExchangeService(db).save_credentials(user, account_id, payload)
    return success(jsonable_encoder(data))


@router.delete("/accounts/{account_id}/credentials")
def delete_credentials(
    account_id: str,
    user: UserContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JSONResponse:
    data = ExchangeService(db).delete_credentials(user, account_id)
    return success(jsonable_encoder(data))


@router.post("/accounts/{account_id}/connection/test")
def test_connection(
    account_id: str,
    user: UserContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JSONResponse:
    return success(jsonable_encoder(ExchangeService(db).test_connection(user, account_id)))


@router.get("/accounts/{account_id}/connection/status")
def get_connection_status(
    account_id: str,
    user: UserContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JSONResponse:
    data = ExchangeService(db).connection_status(user, account_id)
    return success(jsonable_encoder(data))


@router.get("/accounts/{account_id}/connection/health")
def get_connection_health(
    account_id: str,
    user: UserContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JSONResponse:
    data = ExchangeService(db).connection_health(user, account_id)
    return success(jsonable_encoder(data))
