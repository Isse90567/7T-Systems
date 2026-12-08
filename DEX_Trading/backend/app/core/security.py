from dataclasses import dataclass
from typing import Any

import jwt
from fastapi import Depends, Header

from app.core.config import Settings, get_settings
from app.core.errors import ForbiddenError, UnauthorizedError
from app.infrastructure.core_services.client import CoreServicesClient


@dataclass(frozen=True)
class UserContext:
    user_id: str
    role: str = "TRADER"


def decode_token(token: str, settings: Settings) -> dict[str, Any]:
    options: Any = {"verify_aud": False}
    if settings.supabase_jwt_secret:
        return jwt.decode(
            token,
            settings.supabase_jwt_secret,
            algorithms=[settings.jwt_algorithm],
            options=options,
        )
    if settings.supabase_jwks_url:
        client = jwt.PyJWKClient(settings.supabase_jwks_url)
        signing_key = client.get_signing_key_from_jwt(token)
        return jwt.decode(token, signing_key.key, algorithms=["RS256"], options=options)
    raise UnauthorizedError("JWT validation is not configured.")


def get_current_user(
    authorization: str | None = Header(default=None),
    settings: Settings = Depends(get_settings),
) -> UserContext:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise UnauthorizedError()
    token = authorization.split(" ", 1)[1]
    if settings.dev_auth_token and token == settings.dev_auth_token:
        return UserContext(user_id=settings.dev_auth_user_id)
    try:
        claims = decode_token(token, settings)
    except jwt.PyJWTError as exc:
        raise UnauthorizedError("Invalid or expired token.") from exc
    subject = claims.get("sub")
    if not subject:
        raise UnauthorizedError("Token has no subject.")
    role = str(claims.get("role", "TRADER")).upper()
    return UserContext(user_id=str(subject), role=role)


def require_own_or_admin(user: UserContext, target_user_id: str) -> None:
    if user.role != "ADMIN" and user.user_id != target_user_id:
        raise ForbiddenError()


def require_active_subscription(
    authorization: str | None = Header(default=None),
    user: UserContext = Depends(get_current_user),
    settings: Settings = Depends(get_settings),
) -> UserContext:
    if not settings.require_subscription or user.role == "ADMIN":
        return user
    token = authorization.split(" ", 1)[-1].strip() if authorization else None
    client = CoreServicesClient()
    ent = client.entitlement(token, "dex-trading")
    if ent is not None:
        active = bool(ent.get("active"))
    else:
        eligibility = client.trading_eligibility(token) or {}
        active = bool(isinstance(eligibility, dict) and (eligibility.get("active") or eligibility.get("eligible")))
    if not active:
        raise ForbiddenError("Active subscription required.")
    return user
