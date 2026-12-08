from datetime import UTC, datetime, timedelta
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

router = APIRouter(prefix="/api/v1", tags=["Subscriptions"])


def _product(db: Session, product_id: str) -> ProductCatalog:
    p = db.query(ProductCatalog).filter((ProductCatalog.id == product_id) | (ProductCatalog.slug == product_id)).first()
    if not p:
        raise ResourceNotFoundError("Product not found.")
    return p


@router.get("/subscriptions")
def list_my_subscriptions(user: UserContext = Depends(get_current_user), db: Session = Depends(get_db)):
    items = db.query(CoreSubscription).filter(CoreSubscription.user_id == user.user_id).order_by(CoreSubscription.created_at.desc()).all()
    return success(jsonable_encoder(items))


@router.get("/subscriptions/{subscription_id}")
def get_subscription(subscription_id: str, user: UserContext = Depends(get_current_user), db: Session = Depends(get_db)):
    item = db.query(CoreSubscription).filter(CoreSubscription.id == subscription_id, CoreSubscription.user_id == user.user_id).first()
    if not item:
        raise ResourceNotFoundError("Subscription not found.")
    return success(jsonable_encoder(item))


@router.post("/subscriptions")
def create_subscription(payload: dict, user: UserContext = Depends(get_current_user), db: Session = Depends(get_db)):
    product = _product(db, str(payload.get("product_id", "")))
    plan_id = str(payload.get("plan_id", ""))
    plan = next((p for p in (product.plans or []) if str(p.get("plan_id")) == plan_id), None)
    if not plan:
        raise ResourceNotFoundError("Plan not found.")
    sub = CoreSubscription(user_id=user.user_id, product_id=product.id, plan_id=plan_id, plan_snapshot=plan, status="PENDING_PAYMENT")
    db.add(sub); db.commit(); db.refresh(sub)
    return success(jsonable_encoder(sub))


@router.get("/subscriptions/product/{product_id}")
def get_subscription_for_product(product_id: str, user: UserContext = Depends(get_current_user), db: Session = Depends(get_db)):
    product = _product(db, product_id)
    item = db.query(CoreSubscription).filter(CoreSubscription.user_id == user.user_id, CoreSubscription.product_id == product.id).order_by(CoreSubscription.created_at.desc()).first()
    return success(jsonable_encoder(item))
