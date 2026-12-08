from decimal import Decimal
from fastapi import APIRouter, Depends
from fastapi.encoders import jsonable_encoder
from sqlalchemy.orm import Session

from app.core.errors import ResourceNotFoundError, ValidationError
from app.core.responses import success
from app.core.security import UserContext, get_current_user
from app.features.catalog.models import ProductCatalog
from app.features.payments.models import CorePayment
from app.features.subscriptions.models_v1 import CoreSubscription
from app.shared.database.session import get_db

router = APIRouter(prefix="/api/v2/subscriptions", tags=["Subscriptions-Compat"])


def _product(db: Session, product_id: str) -> ProductCatalog:
    p = db.query(ProductCatalog).filter((ProductCatalog.id == product_id) | (ProductCatalog.slug == product_id)).first()
    if not p:
        raise ResourceNotFoundError("Product not found.")
    return p


def _plan(product: ProductCatalog, plan_id: str) -> dict:
    for plan in (product.plans or []):
        if str(plan.get("plan_id")) == plan_id:
            return plan
    raise ResourceNotFoundError("Plan not found.")


@router.get("/plans")
def list_plans(status: str | None = None, db: Session = Depends(get_db)):
    # compat: return plans across products (flatten) for Spot UI; include product_id
    items = []
    for p in db.query(ProductCatalog).all():
        for plan in (p.plans or []):
            if status == "ACTIVE" and not plan.get("is_active", True):
                continue
            items.append({"id": plan.get("plan_id"), "product_id": p.id, "product_slug": p.slug, "name": plan.get("name"), "monthly_price": plan.get("monthly_price"), "currency": plan.get("currency", "USDT"), "duration_days": plan.get("duration_days", 30), "is_active": plan.get("is_active", True), "installments": plan.get("installments", [])})
    return success(jsonable_encoder(items))


@router.post("")
def start_subscription(payload: dict, user: UserContext = Depends(get_current_user), db: Session = Depends(get_db)):
    product = _product(db, str(payload.get("product_id") or payload.get("product_slug") or "spot-automation"))
    plan = _plan(product, str(payload.get("plan_id") or "spot-monthly"))
    sub = CoreSubscription(user_id=user.user_id, product_id=product.id, plan_id=plan["plan_id"], plan_snapshot=plan, status="PENDING_PAYMENT")
    db.add(sub); db.commit(); db.refresh(sub)
    return success(jsonable_encoder(sub))


@router.get("/me")
def get_my_subscription(user: UserContext = Depends(get_current_user), db: Session = Depends(get_db)):
    sub = db.query(CoreSubscription).filter(CoreSubscription.user_id == user.user_id).order_by(CoreSubscription.created_at.desc()).first()
    return success(jsonable_encoder(sub))


@router.get("/me/history")
def history(user: UserContext = Depends(get_current_user), db: Session = Depends(get_db)):
    items = db.query(CoreSubscription).filter(CoreSubscription.user_id == user.user_id).order_by(CoreSubscription.created_at.desc()).all()
    return success(jsonable_encoder(items))


@router.post("/payments")
def create_payment(payload: dict, user: UserContext = Depends(get_current_user), db: Session = Depends(get_db)):
    # compat wrapper used by Spot frontend
    payload = dict(payload)
    payload.setdefault("product_id", "spot-automation")
    from app.features.payments.routes import initiate_payment as _init
    return _init(payload, user=user, db=db)


@router.post("/payments/{payment_id}/verify")
def verify_payment(payment_id: str, payload: dict, user: UserContext = Depends(get_current_user), db: Session = Depends(get_db)):
    from app.features.payments.routes import verify_payment as _verify
    return _verify(payment_id, payload, user=user, db=db)


@router.get("/payments")
def list_payments(status: str | None = None, user: UserContext = Depends(get_current_user), db: Session = Depends(get_db)):
    q = db.query(CorePayment).filter(CorePayment.user_id == user.user_id)
    if status: q = q.filter(CorePayment.status == status)
    return success(jsonable_encoder(q.order_by(CorePayment.created_at.desc()).all()))


@router.get("/billing/invoices")
def invoices(user: UserContext = Depends(get_current_user), db: Session = Depends(get_db)):
    q = db.query(CorePayment).filter(CorePayment.user_id == user.user_id).order_by(CorePayment.created_at.desc()).all()
    # map payments to invoice-like records for compat
    items = [{"id": p.id, "subscription_id": p.subscription_id, "user_id": p.user_id, "installment_number": p.installment_number or 1, "amount": str(p.amount), "currency": p.currency, "invoice_status": "PAID" if p.status=="CONFIRMED" else "PENDING", "due_date": p.created_at, "paid_at": p.confirmed_at, "created_at": p.created_at} for p in q]
    return success(jsonable_encoder(items))


@router.get("/billing/upcoming")
def upcoming(user: UserContext = Depends(get_current_user)):
    return success([])


@router.get("/billing/overdue")
def overdue(user: UserContext = Depends(get_current_user)):
    return success([])
