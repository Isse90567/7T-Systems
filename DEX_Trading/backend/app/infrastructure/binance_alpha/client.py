from typing import Any

import httpx

from app.core.config import get_settings


class AlphaError(Exception):
    pass


class BinanceAlphaClient:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.base_url = self.settings.binance_alpha_base_url.rstrip("/")

    async def _get(self, path: str, params: dict[str, Any] | None = None) -> Any:
        async with httpx.AsyncClient(timeout=25) as client:
            response = await client.get(f"{self.base_url}{path}", params=params)
            response.raise_for_status()
            payload = response.json()
        if str(payload.get("code")) not in {"0", "000000"} or payload.get("success") is False:
            raise AlphaError(payload.get("message") or "Binance Alpha request failed.")
        return payload.get("data")

    async def token_list(self) -> list[dict[str, Any]]:
        data = await self._get(self.settings.binance_alpha_token_list_path)
        return data if isinstance(data, list) else []

    async def ticker(self, symbol: str) -> dict[str, Any]:
        return await self._get("/bapi/defi/v1/public/alpha-trade/ticker", {"symbol": symbol}) or {}

    async def klines(self, symbol: str, interval: str = "1h", limit: int = 25) -> list[list[Any]]:
        return (
            await self._get(
                "/bapi/defi/v1/public/alpha-trade/klines",
                {"symbol": symbol, "interval": interval, "limit": limit},
            )
            or []
        )

    async def agg_trades(self, symbol: str, limit: int = 500) -> list[dict[str, Any]]:
        return (
            await self._get(
                "/bapi/defi/v1/public/alpha-trade/agg-trades", {"symbol": symbol, "limit": limit}
            )
            or []
        )


def normalize_token(token: dict[str, Any]) -> dict[str, Any]:
    return {
        "token_id": str(token.get("tokenId") or ""),
        "alpha_id": str(token.get("alphaId") or ""),
        "chain_id": str(token.get("chainId") or ""),
        "chain_name": str(token.get("chainName") or ""),
        "address": str(token.get("contractAddress") or ""),
        "symbol": str(token.get("symbol") or ""),
        "name": str(token.get("name") or ""),
        "decimals": int(token.get("decimals") or 0),
        "price": _number(token.get("price")),
        "percent_change_24h": _number(token.get("percentChange24h")),
        "volume_24h": _number(token.get("volume24h")),
        "market_cap": _number(token.get("marketCap")),
        "fdv": _number(token.get("fdv")),
        "liquidity": _number(token.get("liquidity")),
        "holders": int(_number(token.get("holders"))),
        "count_24h": int(_number(token.get("count24h"))),
        "listing_time": int(_number(token.get("listingTime"))),
        "offline": bool(token.get("offline")),
        "offsell": bool(token.get("offsell")),
        "stock_state": bool(token.get("stockState")),
        "fully_delisted": bool(token.get("fullyDelisted")),
        "rwa_info": token.get("rwaInfo"),
        "raw": token,
    }


def is_solana_candidate(token: dict[str, Any]) -> bool:
    return (
        str(token.get("chain_id")) == "CT_501"
        and bool(token.get("address"))
        and not token.get("offline")
        and not token.get("offsell")
        and not token.get("stock_state")
        and not token.get("fully_delisted")
        and not token.get("rwa_info")
    )


def _number(value: Any) -> float:
    try:
        return float(value or 0)
    except (TypeError, ValueError):
        return 0.0
