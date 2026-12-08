from fastapi import APIRouter, Depends, Request
from fastapi.responses import JSONResponse

from app.core.security import UserContext, get_current_user, require_role
from app.infrastructure.core_services.client import CoreServicesClient

router = APIRouter(prefix="/api/v2", tags=["Subscriptions"])


def _token(request: Request) -> str:
    return request.headers.get("authorization", "").removeprefix("Bearer ").strip()


def _forward(r):
    try:
        return JSONResponse(status_code=r.status_code, content=r.json())
    except Exception:
        return JSONResponse(status_code=r.status_code, content={"success": False, "error": {"code": "UPSTREAM_ERROR", "message": r.text}})


async def _body(request: Request):
    try:
        return await request.json()
    except Exception:
        return None


@router.get("/subscriptions/plans")
def list_plans(status: str | None = None):
    return _forward(CoreServicesClient().get("/api/v2/subscriptions/plans", params={"status": status}))


@router.post("/subscriptions")
async def start_subscription(request: Request, user: UserContext = Depends(get_current_user)):
    return _forward(CoreServicesClient().post("/api/v2/subscriptions", token=_token(request), json=await _body(request)))


@router.get("/subscriptions/me")
def get_my_subscription(request: Request, user: UserContext = Depends(get_current_user)):
    return _forward(CoreServicesClient().get("/api/v2/subscriptions/me", token=_token(request)))


@router.get("/subscriptions/me/history")
def subscription_history(request: Request, status: str | None = None, page: int = 1, page_size: int = 20, user: UserContext = Depends(get_current_user)):
    return _forward(CoreServicesClient().get("/api/v2/subscriptions/me/history", token=_token(request), params={"status": status, "page": page, "page_size": page_size}))


@router.post("/subscriptions/{subscription_id}/cancel")
async def cancel_subscription(subscription_id: str, request: Request, user: UserContext = Depends(get_current_user)):
    return _forward(CoreServicesClient().post(f"/api/v2/subscriptions/{subscription_id}/cancel", token=_token(request)))


@router.post("/subscriptions/payments")
async def generate_payment(request: Request, user: UserContext = Depends(get_current_user)):
    return _forward(CoreServicesClient().post("/api/v2/subscriptions/payments", token=_token(request), json=await _body(request)))


@router.post("/subscriptions/payments/{payment_id}/verify")
async def verify_payment(payment_id: str, request: Request, user: UserContext = Depends(get_current_user)):
    return _forward(CoreServicesClient().post(f"/api/v2/subscriptions/payments/{payment_id}/verify", token=_token(request), json=await _body(request)))


@router.get("/subscriptions/payments")
def list_payments(request: Request, status: str | None = None, page: int = 1, page_size: int = 20, user: UserContext = Depends(get_current_user)):
    return _forward(CoreServicesClient().get("/api/v2/subscriptions/payments", token=_token(request), params={"status": status, "page": page, "page_size": page_size}))


@router.get("/subscriptions/billing/invoices")
def list_invoices(request: Request, status: str | None = None, page: int = 1, page_size: int = 20, user: UserContext = Depends(get_current_user)):
    return _forward(CoreServicesClient().get("/api/v2/subscriptions/billing/invoices", token=_token(request), params={"status": status, "page": page, "page_size": page_size}))


@router.get("/subscriptions/billing/upcoming")
def upcoming(request: Request, user: UserContext = Depends(get_current_user)):
    return _forward(CoreServicesClient().get("/api/v2/subscriptions/billing/upcoming", token=_token(request)))


@router.get("/subscriptions/billing/overdue")
def overdue(request: Request, user: UserContext = Depends(get_current_user)):
    return _forward(CoreServicesClient().get("/api/v2/subscriptions/billing/overdue", token=_token(request)))
