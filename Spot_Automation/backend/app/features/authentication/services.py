from typing import Any

from sqlalchemy.orm import Session

from app.core.security import UserContext
from app.features.authentication.schemas import CurrentUserSchema, TradingEligibilitySchema
from app.features.exchanges.credentials import get_user_binance_client
from app.features.exchanges.repositories import ExchangeRepository
from app.features.subscriptions.repositories import SubscriptionRepository
from app.infrastructure.core_services.client import CoreServicesClient
from app.features.users.repositories import UserRepository
from app.infrastructure.binance.errors import ExchangeError

MINIMUM_USDT_BALANCE = 100.0


class AuthenticationService:
    def __init__(self, db: Session) -> None:
        self.users = UserRepository(db)
        self.subscriptions = SubscriptionRepository(db)
        self.exchanges = ExchangeRepository(db)

    def get_current_user_info(self, user: UserContext) -> CurrentUserSchema:
        role_record = self.users.get_role(user.user_id)
        role = role_record.role if role_record else user.role
        return CurrentUserSchema(
            user_id=user.user_id,
            role=role,
            email=None,
            permissions=self._permissions(role),
        )

    def get_trading_eligibility(self, user: UserContext, token: str | None = None) -> TradingEligibilitySchema:
        checks: dict[str, Any] = {
            "role": user.role,
            "subscription": "INACTIVE",
            "exchange_connection": "INVALID",
            "available_usdt_balance": 0.0,
            "minimum_required_balance": MINIMUM_USDT_BALANCE,
        }

        role_record = self.users.get_role(user.user_id)
        role = role_record.role if role_record else user.role
        checks["role"] = role
        if role != "TRADER":
            return TradingEligibilitySchema(
                eligible=False, checks=checks, reason="User role is not TRADER."
            )

        subscription = self.subscriptions.get_active_subscription(user.user_id)
        subscription_status = subscription.subscription_status if subscription else "INACTIVE"
        checks["subscription"] = subscription_status
        if subscription_status != "ACTIVE":
            return TradingEligibilitySchema(
                eligible=False, checks=checks, reason="Subscription is not ACTIVE."
            )

        connection = self.exchanges.get_valid_connection(user.user_id)
        checks["exchange_connection"] = "VALID" if connection else "INVALID"
        if not connection:
            return TradingEligibilitySchema(
                eligible=False, checks=checks, reason="Exchange connection is not VALID."
            )

        try:
            balance = get_user_binance_client(self.exchanges.db, user.user_id).available_usdt()
        except ExchangeError as exc:
            return TradingEligibilitySchema(
                eligible=False, checks=checks, reason=f"Binance balance is unavailable: {exc}"
            )
        checks["available_usdt_balance"] = balance
        if balance <= MINIMUM_USDT_BALANCE:
            return TradingEligibilitySchema(
                eligible=False,
                checks=checks,
                reason="Available USDT balance must be greater than 100.",
            )

        return TradingEligibilitySchema(eligible=True, checks=checks)

    @staticmethod
    def _permissions(role: str) -> list[str]:
        if role == "ADMIN":
            return ["admin:users:read", "admin:users:write", "platform:monitor"]
        return ["account:read", "account:write", "trading:read", "trading:execute"]
