import time
from typing import Any

import httpx

from app.core.config import get_settings
from app.core.metrics import RPC_ERRORS, RPC_LATENCY
from app.shared.solana import SolanaError, parse_mint


class SolanaRPC:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.url = self.settings.solana_rpc_url

    async def call(self, method: str, params: list[Any] | None = None) -> Any:
        started = time.monotonic()
        try:
            async with httpx.AsyncClient(timeout=25) as client:
                response = await client.post(
                    self.url,
                    json={"jsonrpc": "2.0", "id": 1, "method": method, "params": params or []},
                )
                response.raise_for_status()
                payload = response.json()
        except Exception as exc:
            RPC_ERRORS.labels(method).inc()
            raise SolanaError(f"Solana RPC request failed: {exc}") from exc
        finally:
            RPC_LATENCY.labels(method).observe(time.monotonic() - started)
        if payload.get("error"):
            RPC_ERRORS.labels(method).inc()
            raise SolanaError(str(payload["error"]))
        return payload.get("result")

    async def get_balance(self, address: str) -> int:
        result = await self.call(
            "getBalance", [address, {"commitment": self.settings.solana_commitment}]
        )
        return int((result or {}).get("value", 0))

    async def get_account_info(self, address: str, encoding: str = "base64") -> Any:
        result = await self.call(
            "getAccountInfo",
            [address, {"encoding": encoding, "commitment": self.settings.solana_commitment}],
        )
        return (result or {}).get("value")

    async def get_mint_info(self, mint: str) -> dict[str, Any]:
        import base64

        account = await self.get_account_info(mint, "base64")
        if not account or not account.get("data"):
            raise SolanaError("Mint account not found.")
        raw = account["data"][0] if isinstance(account["data"], list) else account["data"]
        return {**parse_mint(base64.b64decode(raw)), "owner_program": account.get("owner")}

    async def get_token_supply(self, mint: str) -> dict[str, Any]:
        result = await self.call(
            "getTokenSupply", [mint, {"commitment": self.settings.solana_commitment}]
        )
        return (result or {}).get("value") or {}

    async def get_token_holders(self, mint: str) -> list[dict[str, Any]]:
        result = await self.call(
            "getTokenLargestAccounts", [mint, {"commitment": self.settings.solana_commitment}]
        )
        accounts = (result or {}).get("value") or []
        addresses = [item["address"] for item in accounts if item.get("address")]
        if not addresses:
            return []
        details = await self.call(
            "getMultipleAccounts",
            [
                addresses,
                {"encoding": "jsonParsed", "commitment": self.settings.solana_commitment},
            ],
        )
        holders: list[dict[str, Any]] = []
        for item in (details or {}).get("value") or []:
            if not item:
                continue
            parsed = ((item.get("data") or {}).get("parsed") or {}).get("info") or {}
            owner = parsed.get("owner")
            amount = ((parsed.get("tokenAmount") or {}).get("amount")) or "0"
            if owner:
                holders.append({"owner": owner, "amount": int(amount)})
        return holders

    async def get_transaction(self, signature: str) -> Any:
        return await self.call(
            "getTransaction",
            [
                signature,
                {
                    "encoding": "jsonParsed",
                    "commitment": self.settings.solana_commitment,
                    "maxSupportedTransactionVersion": 0,
                },
            ],
        )
