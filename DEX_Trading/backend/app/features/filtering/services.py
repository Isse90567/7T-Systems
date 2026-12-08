import asyncio
from datetime import UTC, datetime, timedelta
from typing import Any

from app.core.config import get_settings
from app.features.filtering.repositories import save_evaluation
from app.features.filtering.rules import evaluate_token
from app.infrastructure.binance_web3.client import BinanceWeb3Client
from app.infrastructure.solana.rpc import SolanaRPC
from app.shared.database.session import SessionLocal


async def evaluate_and_store(token: dict[str, Any], discovery_event_id: str) -> dict[str, Any]:
    settings = get_settings()
    rpc = SolanaRPC()
    web3 = BinanceWeb3Client()
    address = token["address"]

    async def safe(coro: Any, fallback: Any) -> Any:
        try:
            return await coro
        except Exception:
            return fallback

    mint, holders, advanced, dev = await asyncio.gather(
        safe(rpc.get_mint_info(address), None),
        safe(rpc.get_token_holders(address), None),
        safe(web3.advanced_info(address), None),
        safe(web3.dev_info(address), None),
    )
    result = evaluate_token(token, mint, holders, advanced, dev, settings)
    expires_at = datetime.now(UTC) + timedelta(seconds=settings.evaluation_ttl_seconds)
    with SessionLocal() as db:
        evaluation = save_evaluation(
            db,
            chain_id=token["chain_id"],
            token_address=address,
            token_symbol=token.get("symbol", ""),
            token_name=token.get("name", ""),
            rule_version=settings.rule_version,
            discovery_event_id=discovery_event_id,
            decision=result["decision"],
            expires_at=expires_at,
            summary=result["summary"],
            findings=result["findings"],
        )
    return {
        "evaluation_id": evaluation.id,
        "decision": result["decision"],
        "summary": result["summary"],
        "token": token,
        "findings": result["findings"],
    }
