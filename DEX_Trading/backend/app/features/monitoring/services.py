from datetime import UTC, datetime
from decimal import Decimal
from typing import Any

from app.features.monitoring.repositories import upsert
from app.features.trading import repositories as trading_repo
from app.infrastructure.solana.rpc import SolanaRPC


def _sol(lamports: int) -> Decimal:
    return Decimal(lamports) / Decimal(1_000_000_000)


def _token_delta(meta: dict[str, Any], wallet: str, mint: str) -> tuple[Decimal | None, int]:
    pre = {
        (item.get("mint"), item.get("owner")): int(
            (item.get("uiTokenAmount") or {}).get("amount") or 0
        )
        for item in meta.get("preTokenBalances") or []
    }
    decimals = 0
    delta: int | None = None
    for item in meta.get("postTokenBalances") or []:
        if item.get("mint") != mint or item.get("owner") != wallet:
            continue
        decimals = int((item.get("uiTokenAmount") or {}).get("decimals") or 0)
        delta = int((item.get("uiTokenAmount") or {}).get("amount") or 0) - pre.get(
            (mint, wallet), 0
        )
    if delta is None:
        return None, decimals
    return Decimal(delta) / (Decimal(10) ** decimals), decimals


async def verify_transaction(signature: str, execution_id: str) -> dict[str, Any]:
    rpc = SolanaRPC()
    transaction = await rpc.get_transaction(signature)
    from app.shared.database.session import SessionLocal

    with SessionLocal() as db:
        execution = trading_repo.get_execution(db, execution_id)
        if execution is None:
            return {"status": "UNKNOWN", "signature": signature}
        if not transaction:
            upsert(
                db,
                execution.id,
                {
                    "transaction_signature": signature,
                    "wallet_address": execution.wallet_address,
                    "token_address": execution.token_address,
                    "verification_status": "PENDING",
                },
            )
            return {"status": "PENDING", "signature": signature}

        meta = transaction.get("meta") or {}
        if meta.get("err"):
            reason = str(meta.get("err"))
            upsert(
                db,
                execution.id,
                {
                    "transaction_signature": signature,
                    "wallet_address": execution.wallet_address,
                    "token_address": execution.token_address,
                    "verification_status": "FAILED",
                    "verified_at": datetime.now(UTC),
                },
            )
            trading_repo.update_execution(
                db,
                execution,
                {
                    "status": "FAILED",
                    "failure_reason": reason[:1000],
                    "completed_at": datetime.now(UTC),
                },
            )
            return {"status": "FAILED", "signature": signature, "error": reason}

        keys = [
            item.get("pubkey") if isinstance(item, dict) else str(item)
            for item in (transaction.get("transaction") or {})
            .get("message", {})
            .get("accountKeys", [])
        ]
        wallet_index = (
            keys.index(execution.wallet_address) if execution.wallet_address in keys else None
        )
        pre_balances = meta.get("preBalances") or []
        post_balances = meta.get("postBalances") or []
        sol_spent: Decimal | None = None
        if (
            wallet_index is not None
            and wallet_index < len(pre_balances)
            and wallet_index < len(post_balances)
        ):
            lamports = int(pre_balances[wallet_index]) - int(post_balances[wallet_index])
            sol_spent = _sol(max(lamports, 0))
        token_received, _decimals = _token_delta(
            meta, execution.wallet_address, execution.token_address
        )
        price = None
        if token_received and token_received > 0 and sol_spent is not None:
            price = sol_spent / token_received
        upsert(
            db,
            execution.id,
            {
                "transaction_signature": signature,
                "wallet_address": execution.wallet_address,
                "token_address": execution.token_address,
                "verification_status": "SUCCESS",
                "actual_sol_spent": sol_spent,
                "actual_token_received": token_received,
                "transaction_fee": _sol(int(meta.get("fee") or 0)),
                "block_slot": transaction.get("slot"),
                "block_time": datetime.fromtimestamp(transaction["blockTime"], UTC)
                if transaction.get("blockTime")
                else None,
                "verified_at": datetime.now(UTC),
            },
        )
        trading_repo.update_execution(
            db,
            execution,
            {
                "status": "SUCCESS",
                "actual_sol_spent": sol_spent,
                "actual_token_received": token_received,
                "execution_price": price,
                "completed_at": datetime.now(UTC),
                "failure_reason": None,
            },
        )
        return {"status": "SUCCESS", "signature": signature}
