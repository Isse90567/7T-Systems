from typing import Any

import httpx

from app.core.config import get_settings


class CoreServicesClient:
    def __init__(self) -> None:
        self.base = get_settings().core_services_url.rstrip("/")

    def _headers(self, token: str | None) -> dict[str, str]:
        return {"Authorization": f"Bearer {token}"} if token else {}

    def _get_data(self, path: str, token: str | None) -> Any | None:
        r = httpx.get(f"{self.base}{path}", headers=self._headers(token), timeout=10.0)
        if r.status_code != 200:
            return None
        body = r.json()
        return body.get("data") if isinstance(body, dict) else None

    def me(self, token: str | None) -> Any | None:
        return self._get_data("/api/v2/authorization/me", token)

    def subscription(self, token: str | None) -> Any | None:
        return self._get_data("/api/v2/subscriptions/me", token)

    def entitlement(self, token: str | None, product_slug: str) -> dict[str, Any] | None:
        data = self._get_data(f"/api/v1/entitlements/{product_slug}", token)
        return data if isinstance(data, dict) else None

    def trading_eligibility(self, token: str | None) -> Any | None:
        return self._get_data("/api/v2/authorization/me/trading-eligibility", token)
