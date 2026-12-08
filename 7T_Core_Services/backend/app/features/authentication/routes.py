from fastapi import APIRouter, Depends
from fastapi.encoders import jsonable_encoder
from sqlalchemy.orm import Session

from app.core.responses import success
from app.core.security import UserContext, get_current_user
from app.shared.database.session import get_db
from app.features.subscriptions.models_v1 import CoreSubscription

router = APIRouter(prefix="/api/v2/authorization", tags=["Authorization"])


@router.get("/me")
def get_me(user: UserContext = Depends(get_current_user)) -> dict:
    # Identity source: Supabase JWT (verified). Profile fields live in Supabase user_metadata.
    return success({"user_id": user.user_id, "role": user.role, "email": None})


@router.get("/me/trading-eligibility")
def get_trading_eligibility(user: UserContext = Depends(get_current_user), db: Session = Depends(get_db)) -> dict:
    sub = db.query(CoreSubscription).filter(CoreSubscription.user_id == user.user_id, CoreSubscription.status == "ACTIVE").order_by(CoreSubscription.created_at.desc()).first()
    eligible = bool(sub)
    return success({"eligible": eligible, "reasons": [] if eligible else ["active subscription required"], "checks": {"role": True, "subscription": eligible}})
