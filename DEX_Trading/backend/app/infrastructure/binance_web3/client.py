import base64
import hashlib
import hmac
import json
from datetime import UTC, datetime
from typing import Any
from urllib.parse import quote, urlencode

import httpx

from app.core.config import get_settings


class Web3APIError(Exception):
    def __init__(self, code: Any, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(f"{code}: {message}")


class BinanceWeb3Client:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.base_url = self.settings.binance_web3_base_url.rstrip("/")

    def _headers(self, timestamp: str, signature: str) -> dict[str, str]:
        return {
            "X-OC-APIKEY": self.settings.binance_web3_api_key,
            "X-OC-TIMESTAMP": timestamp,
            "X-OC-SIGN": signature,
            "Accept": "application/json",
        }

    def _signed(
        self,
        method: str,
        path: str,
        params: dict[str, Any] | None = None,
        body: dict[str, Any] | None = None,
    ) -> tuple[str, dict[str, str], str | None]:
        if not self.settings.web3_configured:
            raise Web3APIError("NOT_CONFIGURED", "Binance Web3 API credentials are not configured.")
        query = urlencode(params or {}, doseq=True, safe="", quote_via=quote)
        request_path = f"/build{path}" + (f"?{query}" if query else "")
        raw_body = json.dumps(body, separators=(",", ":")) if body is not None else ""
        timestamp = datetime.now(UTC).isoformat(timespec="milliseconds").replace("+00:00", "Z")
        pre_hash = f"{timestamp}{method.upper()}{request_path}{raw_body}"
        signature = base64.b64encode(
            hmac.new(
                self.settings.binance_web3_api_secret.encode("utf-8"),
                pre_hash.encode("utf-8"),
                hashlib.sha256,
            ).digest()
        ).decode("ascii")
        return request_path, self._headers(timestamp, signature), raw_body or None

    async def _request(
        self,
        method: str,
        path: str,
        params: dict[str, Any] | None = None,
        body: dict[str, Any] | None = None,
    ) -> Any:
        request_path, headers, raw_body = self._signed(method, path, params, body)
        if raw_body is not None:
            headers["Content-Type"] = "application/json"
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.request(
                method, f"{self.base_url}{request_path}", headers=headers, content=raw_body
            )
        try:
            payload = response.json()
        except ValueError as exc:
            raise Web3APIError(
                response.status_code, "Invalid response from Binance Web3 API."
            ) from exc
        code = payload.get("code", payload.get("success"))
        if code not in (0, "0", "000000", True):
            raise Web3APIError(
                code, str(payload.get("msg") or payload.get("message") or "Request failed.")
            )
        return payload.get("data")

    async def quote(
        self, from_token: str, to_token: str, amount: int, wallet: str
    ) -> list[dict[str, Any]]:
        data = await self._request(
            "GET",
            "/api/v1/dex/aggregator/quote",
            {
                "binanceChainId": self.settings.solana_chain_id,
                "amount": str(amount),
                "fromTokenAddress": from_token,
                "toTokenAddress": to_token,
                "userWalletAddress": wallet,
            },
        )
        if isinstance(data, list):
            return data
        return []

    async def swap(
        self,
        quote_id: str,
        from_token: str,
        to_token: str,
        amount: int,
        wallet: str,
        slippage: float,
    ) -> dict[str, Any]:
        data = await self._request(
            "GET",
            "/api/v1/dex/aggregator/swap",
            {
                "binanceChainId": self.settings.solana_chain_id,
                "amount": str(amount),
                "fromTokenAddress": from_token,
                "toTokenAddress": to_token,
                "userWalletAddress": wallet,
                "quoteId": quote_id,
                "slippagePercent": f"{slippage:g}",
            },
        )
        return data if isinstance(data, dict) else {}

    async def broadcast(self, signed_transaction: str, wallet: str) -> dict[str, Any]:
        data = await self._request(
            "POST",
            "/api/v1/dex/pre-transaction/broadcast-transaction",
            body={
                "binanceChainId": self.settings.solana_chain_id,
                "address": wallet,
                "signedTransaction": signed_transaction,
            },
        )
        return data if isinstance(data, dict) else {}

    async def advanced_info(self, token_address: str) -> dict[str, Any]:
        data = await self._request(
            "GET",
            "/api/v1/dex/market/token/advanced-info",
            {
                "binanceChainId": self.settings.solana_chain_id,
                "tokenContractAddress": token_address,
            },
        )
        return data if isinstance(data, dict) else {}

    async def token_holders(self, token_address: str) -> dict[str, Any]:
        data = await self._request(
            "GET",
            "/api/v1/dex/market/token/holder",
            {
                "binanceChainId": self.settings.solana_chain_id,
                "tokenContractAddress": token_address,
                "page": 1,
                "pageSize": 20,
            },
        )
        return data if isinstance(data, dict) else {}

    async def top_traders(self, token_address: str) -> dict[str, Any]:
        data = await self._request(
            "GET",
            "/api/v1/dex/market/token/top-trader",
            {
                "binanceChainId": self.settings.solana_chain_id,
                "tokenContractAddress": token_address,
                "page": 1,
                "pageSize": 20,
            },
        )
        return data if isinstance(data, dict) else {}

    async def dev_info(self, token_address: str) -> dict[str, Any]:
        data = await self._request(
            "GET",
            "/api/v1/dex/market/memepump/tokenDevInfo",
            {
                "binanceChainId": self.settings.solana_chain_id,
                "tokenContractAddress": token_address,
            },
        )
        return data if isinstance(data, dict) else {}


def extract_unsigned_transaction(data: dict[str, Any]) -> str | None:
    tx = data.get("tx") if isinstance(data.get("tx"), dict) else data
    for key in ("data", "transaction", "signedTransaction", "swapTransaction"):
        value = tx.get(key)
        if isinstance(value, str) and value:
            return value
    data_list = data.get("dataList")
    if isinstance(data_list, list):
        for item in data_list:
            if isinstance(item, dict) and isinstance(item.get("data"), str):
                return item["data"]
    return None
