from datetime import datetime

from fastapi import APIRouter, Depends
from fastapi.encoders import jsonable_encoder
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session

from app.core.pagination import Pagination
from app.core.responses import paginated, success
from app.core.security import UserContext, get_current_user, require_role
from app.features.subscriptions.schemas import (
    ChangePlanRequest,
    PaymentInstructionRequest,
    PaymentVerifyRequest,
    PlanCreateRequest,
    PlanStatusRequest,
    PlanUpdateRequest,
    RefundRequest,
    SubscriptionCreateRequest,
)
from app.features.subscriptions.services import SubscriptionService
from app.shared.database.session import get_db

router = APIRouter(prefix="/api/v2/subscriptions", tags=["Subscriptions"])


@router.get("/plans")
def list_plans(
    db: Session = Depends(get_db),
) -> JSONResponse:
    return success(jsonable_encoder(SubscriptionService(db).list_plans(active_only=True)))


@router.post("/plans")
def create_plan(
    payload: PlanCreateRequest,
    admin: UserContext = Depends(require_role("ADMIN")),
    db: Session = Depends(get_db),
) -> JSONResponse:
    return success(jsonable_encoder(SubscriptionService(db).create_plan(payload)))


@router.get("/plans/{plan_id}")
def get_plan(plan_id: str, db: Session = Depends(get_db)) -> JSONResponse:
    return success(jsonable_encoder(SubscriptionService(db).get_plan(plan_id)))


@router.patch("/plans/{plan_id}")
def update_plan(
    plan_id: str,
    payload: PlanUpdateRequest,
    admin: UserContext = Depends(require_role("ADMIN")),
    db: Session = Depends(get_db),
) -> JSONResponse:
    return success(jsonable_encoder(SubscriptionService(db).update_plan(plan_id, payload)))


@router.patch("/plans/{plan_id}/status")
def set_plan_status(
    plan_id: str,
    payload: PlanStatusRequest,
    admin: UserContext = Depends(require_role("ADMIN")),
    db: Session = Depends(get_db),
) -> JSONResponse:
    return success(jsonable_encoder(SubscriptionService(db).set_plan_status(plan_id, payload)))


@router.post("")
def start_subscription(
    payload: SubscriptionCreateRequest,
    user: UserContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JSONResponse:
    data = SubscriptionService(db).start_subscription(user.user_id, payload)
    return success(jsonable_encoder(data))


@router.get("/me")
def get_my_subscription(
    user: UserContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JSONResponse:
    return success(jsonable_encoder(SubscriptionService(db).get_my_subscription(user.user_id)))


@router.get("/me/history")
def get_my_subscription_history(
    status: str | None = None,
    pagination: Pagination = Depends(),
    user: UserContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JSONResponse:
    items, total = SubscriptionService(db).subscription_history(
        user, status, pagination.offset, pagination.limit
    )
    return paginated(jsonable_encoder(items), total, pagination.page, pagination.limit)


@router.patch("/{subscription_id}/plan")
def change_subscription_plan(
    subscription_id: str,
    payload: ChangePlanRequest,
    user: UserContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JSONResponse:
    data = SubscriptionService(db).change_plan(user, subscription_id, payload)
    return success(jsonable_encoder(data))


@router.post("/{subscription_id}/cancel")
def cancel_subscription(
    subscription_id: str,
    user: UserContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JSONResponse:
    data = SubscriptionService(db).cancel_subscription(user, subscription_id)
    return success(jsonable_encoder(data))


@router.post("/payments")
def generate_payment(
    payload: PaymentInstructionRequest,
    user: UserContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JSONResponse:
    return success(jsonable_encoder(SubscriptionService(db).generate_payment(user, payload)))


@router.post("/payments/{payment_id}/verify")
def verify_payment(
    payment_id: str,
    payload: PaymentVerifyRequest,
    user: UserContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JSONResponse:
    data = SubscriptionService(db).verify_payment(user, payment_id, payload)
    return success(jsonable_encoder(data))


@router.get("/payments")
def list_payments(
    status: str | None = None,
    subscription_id: str | None = None,
    start_date: datetime | None = None,
    end_date: datetime | None = None,
    pagination: Pagination = Depends(),
    user: UserContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JSONResponse:
    items, total = SubscriptionService(db).payment_history(
        user,
        status,
        subscription_id,
        start_date,
        end_date,
        pagination.offset,
        pagination.limit,
    )
    return paginated(jsonable_encoder(items), total, pagination.page, pagination.limit)


@router.get("/payments/{payment_id}")
def get_payment(
    payment_id: str,
    user: UserContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JSONResponse:
    return success(jsonable_encoder(SubscriptionService(db).get_payment(user, payment_id)))


@router.post("/payments/{payment_id}/refund")
def refund_payment(
    payment_id: str,
    payload: RefundRequest,
    admin: UserContext = Depends(require_role("ADMIN")),
    db: Session = Depends(get_db),
) -> JSONResponse:
    data = SubscriptionService(db).refund_payment(payment_id, payload.reason)
    return success(jsonable_encoder(data))


@router.get("/billing/invoices")
def list_invoices(
    status: str | None = None,
    subscription_id: str | None = None,
    pagination: Pagination = Depends(),
    user: UserContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JSONResponse:
    items, total = SubscriptionService(db).list_invoices(
        user, status, subscription_id, pagination.offset, pagination.limit
    )
    return paginated(jsonable_encoder(items), total, pagination.page, pagination.limit)


@router.get("/billing/invoices/{invoice_id}")
def get_invoice(
    invoice_id: str,
    user: UserContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JSONResponse:
    return success(jsonable_encoder(SubscriptionService(db).get_invoice(user, invoice_id)))


@router.get("/billing/upcoming")
def get_upcoming_invoices(
    user: UserContext = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> JSONResponse:
    return success(jsonable_encoder(SubscriptionService(db).upcoming_invoices(user.user_id)))


@router.get("/billing/overdue")
def get_overdue_invoices(
    pagination: Pagination = Depends(),
    admin: UserContext = Depends(require_role("ADMIN")),
    db: Session = Depends(get_db),
) -> JSONResponse:
    items, total = SubscriptionService(db).overdue_invoices(pagination.offset, pagination.limit)
    return paginated(jsonable_encoder(items), total, pagination.page, pagination.limit)
