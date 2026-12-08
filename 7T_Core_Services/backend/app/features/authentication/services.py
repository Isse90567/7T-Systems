from typing import Any

from sqlalchemy.orm import Session

from app.core.security import UserContext
from app.features.authentication.schemas import CurrentUserSchema, TradingEligibilitySchema
from app.features.subscriptions.repositories import SubscriptionRepository
from app.features.users.repositories import UserRepository


class AuthenticationService:
    def __init__(self, db: Session) -> None:
        self.users = UserRepository(db)
        self.subscriptions = SubscriptionRepository(db)

    def get_current_user_info(self, user: UserContext) -> CurrentUserSchema:
        role_record = self.users.get_role(user.user_id)
        role = role_record.role if role_record else user.role
        return CurrentUserSchema(user_id=user.user_id, role=role, email=None, permissions=self._permissions(role))

    def get_trading_eligibility(self, user: UserContext) -> TradingEligibilitySchema:
        """Core eligibility: role + active subscription. Product-specific checks (exchange/balance) remain in product services."""
        role_record = self.users.get_role(user.user_id)
        role = role_record.role if role_record else user.role
        checks: dict[str, Any] = {"role": role, "subscription": "INACTIVE"}
        if role != "TRADER":
            return TradingEligibilitySchema(eligible=False, checks=checks, reason="User role is not TRADER.")
        subscription = self.subscriptions.get_active_subscription(user.user_id)
        status = subscription.subscription_status if subscription else "INACTIVE"
        checks["subscription"] = status
        if status != "ACTIVE":
            return TradingEligibilitySchema(eligible=False, checks=checks, reason="Subscription is not ACTIVE.")
        return TradingEligibilitySchema(eligible=True, checks=checks)

    @staticmethod
    def _permissions(role: str) -> list[str]:
        if role == "ADMIN":
            return ["admin:users:read", "admin:users:write", "platform:monitor"]
        return ["account:read", "account:write", "trading:read", "trading:execute"]
