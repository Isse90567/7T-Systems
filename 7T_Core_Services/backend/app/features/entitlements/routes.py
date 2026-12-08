from fastapi import APIRouter, Depends, Header
from fastapi.encoders import jsonable_encoder
from sqlalchemy.orm import Session

from app.core.errors import ForbiddenError, ResourceNotFoundError
from app.core.responses import success
from app.core.security import UserContext, get_current_user
from app.features.catalog.models import ProductCatalog
from app.features.subscriptions.models_v1 import CoreSubscription
from app.shared.database.session import get_db

router = APIRouter(prefix="/api/v1/entitlements", tags=["Entitlements"])


@router.get("/{product_slug}")
def entitlement_for_product(product_slug: str, user: UserContext = Depends(get_current_user), db: Session = Depends(get_db)):
    product = db.query(ProductCatalog).filter(ProductCatalog.slug == product_slug).first()
    if not product:
        raise ResourceNotFoundError("Product not found.")
    sub = db.query(CoreSubscription).filter(CoreSubscription.user_id == user.user_id, CoreSubscription.product_id == product.id).order_by(CoreSubscription.created_at.desc()).first()
    active = bool(sub and sub.status == "ACTIVE")
    return success({"product_slug": product_slug, "product_id": product.id, "active": active, "subscription_status": sub.status if sub else "NONE", "subscription_id": sub.id if sub else None, "end_date": sub.end_date.isoformat() if sub and sub.end_date else None})
