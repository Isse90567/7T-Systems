import hashlib
import hmac
import time
from typing import Any
from urllib.parse import urlencode

import httpx

from app.core.config import Settings, get_settings
from app.features.trading.strategy.types import SymbolFilters
from app.infrastructure.binance.errors import ExchangeError


class BinanceClient:
    def __init__(self, settings: Settings | None = None) -> None:
        self.settings = settings or get_settings()
        self.base_url = (
            "https://testnet.binance.vision"
            if self.settings.binance_use_testnet
            else self.settings.binance_base_url
        )

    def _request(
        self, method: str, path: str, params: dict[str, Any] | None = None, signed: bool = False
    ) -> Any:
        if not self.settings.binance_api_key or not self.settings.binance_api_secret:
            raise ExchangeError("Binance credentials are not configured.")
        query: dict[str, Any] = dict(params or {})
        headers = {"X-MBX-APIKEY": self.settings.binance_api_key}
        if signed:
            query["timestamp"] = int(time.time() * 1000)
            query["recvWindow"] = 5000
            encoded = urlencode(query)
            signature = hmac.new(
                self.settings.binance_api_secret.encode(), encoded.encode(), hashlib.sha256
            ).hexdigest()
            query["signature"] = signature
        try:
            response = httpx.request(
                method, f"{self.base_url}{path}", params=query, headers=headers, timeout=15
            )
            response.raise_for_status()
            return response.json()
        except httpx.HTTPStatusError as exc:
            try:
                body = exc.response.json()
                message = str(body["msg"])
                code = int(body["code"])
            except (ValueError, TypeError, KeyError):
                raise ExchangeError(f"Binance request failed: {exc}") from exc
            raise ExchangeError(message, code) from exc
        except (httpx.HTTPError, ValueError) as exc:
            raise ExchangeError(f"Binance request failed: {exc}") from exc

    def exchange_info(self, symbol: str) -> SymbolFilters:
        payload = self._request("GET", "/api/v3/exchangeInfo", {"symbol": symbol})
        info = payload["symbols"][0]
        filters = {item["filterType"]: item for item in info["filters"]}
        price = filters.get("PRICE_FILTER", {})
        lot = filters.get("LOT_SIZE", {})
        notional = filters.get("NOTIONAL", {})
        return SymbolFilters(
            tick_size=float(price.get("tickSize", 0.01)),
            step_size=float(lot.get("stepSize", 0.001)),
            min_price=float(price.get("minPrice", 0.01)),
            min_notional=float(notional.get("minNotional", 10)),
            status=str(info.get("status", "TRADING")),
            is_spot_trading=bool(info.get("isSpotTradingAllowed", True)),
            max_qty=float(lot.get("maxQty", float("inf"))),
            max_notional=float(notional.get("maxNotional", float("inf"))),
        )

    def ask_price(self, symbol: str) -> float:
        payload = self._request("GET", "/api/v3/ticker/bookTicker", {"symbol": symbol})
        return float(payload["askPrice"])

    def available_usdt(self) -> float:
        return self.asset_balance("USDT")[0]

    def asset_balance(self, asset: str = "USDT") -> tuple[float, float]:
        payload = self._request("GET", "/api/v3/account", signed=True)
        for balance in payload.get("balances", []):
            if balance.get("asset") == asset:
                return float(balance.get("free", 0)), float(balance.get("locked", 0))
        return 0.0, 0.0

    def account_equity_usdt(self) -> float:
        payload = self._request("GET", "/api/v3/account", signed=True)
        stable_assets = {"USDT", "USDC", "FDUSD", "TUSD", "BUSD"}
        balances = []
        for balance in payload.get("balances", []):
            asset = str(balance.get("asset", ""))
            amount = float(balance.get("free", 0)) + float(balance.get("locked", 0))
            if asset in stable_assets:
                balances.append((f"{asset}USDT", amount, 1.0))
            elif amount:
                balances.append((f"{asset}USDT", amount, 0.0))
        prices: dict[str, float] = {}
        if any(price == 0 and amount for _, amount, price in balances):
            ticker = self._request("GET", "/api/v3/ticker/price")
            rows = ticker if isinstance(ticker, list) else [ticker]
            for item in rows:
                try:
                    prices[str(item["symbol"])] = float(item["price"])
                except (KeyError, TypeError, ValueError):
                    continue
        total = 0.0
        for symbol, amount, stable_price in balances:
            price = stable_price or prices.get(symbol, 0.0)
            if price > 0:
                total += amount * price
        return total

    def order_fees(self, symbol: str, order_id: str | int, quote_asset: str = "USDT") -> float:
        try:
            trades = self._request(
                "GET", "/api/v3/myTrades", {"symbol": symbol, "orderId": order_id}, signed=True
            )
            return sum(
                float(trade["commission"])
                for trade in trades
                if trade.get("commissionAsset") == quote_asset
            )
        except (ExchangeError, AttributeError, KeyError, TypeError, ValueError):
            return 0.0

    def market_buy(self, symbol: str, quantity: float, client_order_id: str) -> dict[str, Any]:
        return self._request(
            "POST",
            "/api/v3/order",
            {
                "symbol": symbol,
                "side": "BUY",
                "type": "MARKET",
                "quantity": quantity,
                "newClientOrderId": client_order_id,
            },
            signed=True,
        )

    def order_status(
        self, symbol: str, client_order_id: str, order_id: str | int | None = None
    ) -> dict[str, Any]:
        params: dict[str, Any] = {"symbol": symbol}
        if client_order_id:
            params["origClientOrderId"] = client_order_id
        elif order_id:
            params["orderId"] = order_id
        return self._request("GET", "/api/v3/order", params, signed=True)

    def open_orders(self, symbol: str | None = None) -> list[dict[str, Any]]:
        params: dict[str, Any] = {}
        if symbol:
            params["symbol"] = symbol
        payload = self._request("GET", "/api/v3/openOrders", params, signed=True)
        return list(payload)

    def cancel_order(
        self,
        symbol: str,
        client_order_id: str | None = None,
        order_id: str | int | None = None,
    ) -> dict[str, Any]:
        params: dict[str, Any] = {"symbol": symbol}
        if client_order_id:
            params["origClientOrderId"] = client_order_id
        elif order_id:
            params["orderId"] = order_id
        return self._request("DELETE", "/api/v3/order", params, signed=True)

    def market_sell(self, symbol: str, quantity: float, client_order_id: str) -> dict[str, Any]:
        return self._request(
            "POST",
            "/api/v3/order",
            {
                "symbol": symbol,
                "side": "SELL",
                "type": "MARKET",
                "quantity": quantity,
                "newClientOrderId": client_order_id,
            },
            signed=True,
        )

    def place_oco_order(
        self,
        symbol: str,
        quantity: float,
        stop_price: float,
        stop_limit_price: float,
        take_profit_price: float,
        client_order_id: str,
    ) -> dict[str, Any]:
        return self._request(
            "POST",
            "/api/v3/order/oco",
            {
                "symbol": symbol,
                "side": "SELL",
                "quantity": quantity,
                "price": take_profit_price,
                "stopPrice": stop_price,
                "stopLimitPrice": stop_limit_price,
                "stopLimitTimeInForce": "GTC",
                "timeInForce": "GTC",
                "listClientOrderId": client_order_id,
            },
            signed=True,
        )
