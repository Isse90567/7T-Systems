from decimal import Decimal

from fastapi import APIRouter, Depends, Header, Request
from fastapi.encoders import jsonable_encoder
from sqlalchemy.orm import Session

from app.core.errors import ConflictError, ResourceNotFoundError, ValidationError
from app.core.responses import success
from app.core.security import UserContext, get_current_user
from app.features.catalog.models import ProductCatalog
from app.features.payments.bsc import BscVerifier
from app.core.config import get_settings
from app.features.payments.models import CorePayment
from app.features.subscriptions.models_v1 import CoreSubscription
from app.shared.database.session import get_db

router = APIRouter(prefix="/api/v1", tags=["Payments"])


def _get_product(db: Session, product_id: str) -> ProductCatalog:
    p = db.query(ProductCatalog).filter((ProductCatalog.id == product_id) | (ProductCatalog.slug == product_id)).first()
    if not p:
        raise ResourceNotFoundError("Product not found.")
    return p


def _plan(product: ProductCatalog, plan_id: str) -> dict:
    for plan in (product.plans or []):
        if str(plan.get("plan_id")) == plan_id:
            return plan
    raise ResourceNotFoundError("Plan not found.")


@router.post("/payments")
def initiate_payment(payload: dict, user: UserContext = Depends(get_current_user), db: Session = Depends(get_db)):
    product = _get_product(db, str(payload.get("product_id", "")))
    plan = _plan(product, str(payload.get("plan_id", "")))
    provider = str(payload.get("provider", "BSC_USDT")).upper()
    if provider != "BSC_USDT":
        raise ValidationError("Unsupported payment provider.")
    installment_number = int(payload.get("installment_number") or 1)
    installments = plan.get("installments") or [{"installment_number": 1, "amount": plan.get("monthly_price", "0"), "duration_days": plan.get("duration_days", 30)}]
    inst = next((i for i in installments if int(i.get("installment_number", 1)) == installment_number), None)
    if not inst:
        raise ResourceNotFoundError("Installment not found.")
    amount = Decimal(str(inst.get("amount")))
    sub = db.query(CoreSubscription).filter(CoreSubscription.user_id == user.user_id, CoreSubscription.product_id == product.id, CoreSubscription.status.in_(["PENDING_PAYMENT","ACTIVE"])).order_by(CoreSubscription.created_at.desc()).first()
    if not sub:
        sub = CoreSubscription(user_id=user.user_id, product_id=product.id, plan_id=plan["plan_id"], plan_snapshot=plan, status="PENDING_PAYMENT", current_installment=installment_number)
        db.add(sub); db.flush()
    payment = CorePayment(
        user_id=user.user_id,
        product_id=product.id,
        subscription_id=sub.id,
        provider=provider,
        amount=amount,
        currency=str(plan.get("currency", "USDT")),
        status="PENDING",
        kind="PAYMENT",
        installment_number=installment_number,
        verification={"network": "BSC", "to_address": get_settings().bsc_receiving_address, "token_contract": get_settings().bsc_usdt_contract},
        metadata_json={"plan_id": plan["plan_id"]},
    )
    db.add(payment); db.commit(); db.refresh(payment)
    return success(jsonable_encoder({"payment": payment, "instructions": {"provider": provider, "amount": str(amount), "currency": payment.currency, "to_address": payment.verification.get("to_address"), "token_contract": payment.verification.get("token_contract")}}))


@router.get("/payments")
def list_payments(status: str | None = None, user: UserContext = Depends(get_current_user), db: Session = Depends(get_db)):
    q = db.query(CorePayment).filter(CorePayment.user_id == user.user_id)
    if status: q = q.filter(CorePayment.status == status)
    return success(jsonable_encoder(q.order_by(CorePayment.created_at.desc()).all()))


@router.get("/payments/{payment_id}")
def get_payment(payment_id: str, user: UserContext = Depends(get_current_user), db: Session = Depends(get_db)):
    p = db.query(CorePayment).filter(CorePayment.id == payment_id, CorePayment.user_id == user.user_id).first()
    if not p: raise ResourceNotFoundError("Payment not found.")
    return success(jsonable_encoder(p))


@router.post("/payments/{payment_id}/verify")
def verify_payment(payment_id: str, payload: dict, user: UserContext = Depends(get_current_user), db: Session = Depends(get_db)):
    p = db.query(CorePayment).filter(CorePayment.id == payment_id, CorePayment.user_id == user.user_id).first()
    if not p: raise ResourceNotFoundError("Payment not found.")
    if p.status == "CONFIRMED":
        return success(jsonable_encoder(p))
    tx_hash = str(payload.get("tx_hash") or payload.get("transaction_hash") or "").strip()
    if not tx_hash:
        raise ValidationError("tx_hash is required.")
    existing = db.query(CorePayment).filter(CorePayment.provider_ref == tx_hash, CorePayment.id != p.id).first()
    if existing:
        raise ConflictError("Transaction hash already used.")
    result = BscVerifier().verify_usdt_transfer(tx_hash, Decimal(str(p.amount)), str(p.verification.get("to_address") or ""))
    p.provider_ref = tx_hash
    ver = dict(p.verification or {}); ver.update(result); p.verification = ver
    if result.get("ok"):
        p.status = "CONFIRMED"
        from datetime import datetime, UTC
        p.confirmed_at = datetime.now(UTC)
        sub = db.query(CoreSubscription).filter(CoreSubscription.id == p.subscription_id).first()
        if sub:
            sub.status = "ACTIVE"
            sub.latest_payment_id = p.id
            sub.installments_paid = max(sub.installments_paid, int(p.installment_number or 1))
            if not sub.start_date:
                sub.start_date = p.confirmed_at
            # extend end_date by plan duration
            days = int((sub.plan_snapshot or {}).get("duration_days", 30))
            from datetime import timedelta
            base = sub.end_date or p.confirmed_at
            sub.end_date = base + timedelta(days=days)
    else:
        p.status = "PENDING"
    db.commit(); db.refresh(p)
    return success(jsonable_encoder({"payment": p, "verification": result}))


@router.post("/payments/webhook/{provider}")
async def payment_webhook(provider: str, request: Request, db: Session = Depends(get_db)):
    # BSC has no push webhook in this setup; endpoint kept for provider-agnostic interface/idempotent future use.
    body = await request.json() if request.headers.get("content-type","" ).startswith("application/json") else {}
    return success({"provider": provider, "received": True, "ignored": True, "detail": "No webhook configured for provider; use verify endpoint.", "echo_id": body.get("id")})
