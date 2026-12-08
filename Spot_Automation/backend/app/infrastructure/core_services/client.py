import os
from typing import Any

import httpx

from app.core.config import get_settings


class CoreServicesClient:
    def __init__(self) -> None:
        self.base = (os.getenv("CORE_SERVICES_URL") or getattr(get_settings(), "core_services_url", "http://localhost:8100")).rstrip("/")

    def _headers(self, token: str | None) -> dict[str, str]:
        return {"Authorization": f"Bearer {token}"} if token else {}

    def get(self, path: str, token: str | None = None, params: dict[str, Any] | None = None) -> httpx.Response:
        return httpx.get(f"{self.base}{path}", headers=self._headers(token), params=params, timeout=15.0)

    def post(self, path: str, token: str | None = None, json: Any = None) -> httpx.Response:
        return httpx.post(f"{self.base}{path}", headers=self._headers(token), json=json, timeout=15.0)

    def patch(self, path: str, token: str | None = None, json: Any = None) -> httpx.Response:
        return httpx.patch(f"{self.base}{path}", headers=self._headers(token), json=json, timeout=15.0)

    def delete(self, path: str, token: str | None = None) -> httpx.Response:
        return httpx.delete(f"{self.base}{path}", headers=self._headers(token), timeout=15.0)

    def entitlement(self, token: str | None, product_slug: str) -> dict[str, Any] | None:
        r = self.get(f"/api/v1/entitlements/{product_slug}", token=token)
        if r.status_code != 200:
            return None
        body = r.json()
        return body.get("data") if isinstance(body, dict) else None
