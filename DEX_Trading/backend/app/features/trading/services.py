from datetime import UTC, datetime, timedelta
from decimal import Decimal
from typing import Any

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import (
    ApiError,
    ConflictError,
    ResourceNotFoundError,
    ServiceUnavailableError,
    ValidationError,
)
from app.features.filtering.repositories import get_evaluation, list_evaluations
from app.features.monitoring.repositories import get_by_execution
from app.features.trading import repositories as repo
from app.features.trading.models import TradeExecution, UserTradingAccount
from app.features.trading.schemas import (
    ApprovalOut,
    BalanceOut,
    DiscoveryOut,
    ExecutionDetailOut,
    ExecutionOut,
    ReadinessOut,
    TradingConfigOut,
    TradingStatusOut,
    VerificationOut,
    WalletChallengeOut,
    WalletOut,
)
from app.infrastructure.binance_web3.client import (
    BinanceWeb3Client,
    Web3APIError,
    extract_unsigned_transaction,
)
from app.infrastructure.solana.rpc import SolanaRPC
from app.infrastructure.temporal.client import start_workflow
from app.shared.solana import (
    is_valid_pubkey,
    issue_approval_token,
    issue_wallet_challenge,
    verify_approval_token,
    verify_wallet_challenge,
    verify_wallet_signature,
)

STATUSES = {
    "PENDING",
    "AWAITING_APPROVAL",
    "AWAITING_SIGNATURE",
    "PROCESSING",
    "SUCCESS",
    "FAILED",
    "EXPIRED",
}


def wallet_view(
    user_id: str, account: UserTradingAccount | None, challenge: dict[str, str] | None = None
) -> WalletOut:
    if account is None:
        return WalletOut(
            user_id=user_id,
            challenge=WalletChallengeOut(**challenge) if challenge else None,
        )
    return WalletOut(
        id=account.id,
        user_id=user_id,
        wallet_address=account.wallet_address,
        wallet_network=account.wallet_network,
        wallet_status=account.wallet_status,
        auto_trading_enabled=account.auto_trading_enabled,
        connected_at=account.connected_at,
        disconnected_at=account.disconnected_at,
        challenge=WalletChallengeOut(**challenge) if challenge else None,
    )


def get_wallet(db: Session, user_id: str, wallet_address: str | None = None) -> WalletOut:
    account = repo.get_account(db, user_id)
    challenge = None
    if wallet_address:
        if not is_valid_pubkey(wallet_address):
            raise ValidationError("Invalid Solana wallet address.")
        challenge = issue_wallet_challenge(
            user_id,
            wallet_address,
            get_settings().wallet_auth_secret,
            get_settings().wallet_challenge_ttl_seconds,
        )
    return wallet_view(user_id, account, challenge)


def connect_wallet(
    db: Session, user_id: str, wallet_address: str, challenge_token: str, signature: str
) -> WalletOut:
    settings = get_settings()
    if not is_valid_pubkey(wallet_address):
        raise ValidationError("Invalid Solana wallet address.")
    if not verify_wallet_challenge(
        challenge_token, user_id, wallet_address, settings.wallet_auth_secret
    ):
        raise ValidationError("Wallet challenge is invalid or expired.")
    if not verify_wallet_signature(wallet_address, _challenge_message(challenge_token), signature):
        raise ValidationError("Wallet signature verification failed.")
    account = repo.save_account(db, user_id, wallet_address)
    return wallet_view(user_id, account)


def _challenge_message(token: str) -> str:
    import json

    from app.shared.solana import _b64url_decode

    payload = json.loads(_b64url_decode(token.split(".", 1)[0]))
    from app.shared.solana import wallet_challenge_message

    expires_at = datetime.fromtimestamp(int(payload["exp"]), UTC).isoformat()
    return wallet_challenge_message(
        payload["user_id"], payload["wallet_address"], payload["nonce"], expires_at
    )


def disconnect_wallet(db: Session, user_id: str) -> WalletOut:
    account = repo.get_account(db, user_id)
    if account is None:
        raise ResourceNotFoundError("No connected wallet was found.")
    return wallet_view(user_id, repo.disconnect_account(db, account))


async def get_balance(db: Session, user_id: str) -> BalanceOut:
    account = repo.get_account(db, user_id)
    if account is None or account.wallet_status != "CONNECTED":
        raise ResourceNotFoundError("Connect a wallet before checking its balance.")
    lamports = await SolanaRPC().get_balance(account.wallet_address)
    return BalanceOut(
        wallet_address=account.wallet_address,
        lamports=lamports,
        sol=Decimal(lamports) / Decimal(1_000_000_000),
    )


def readiness(account: UserTradingAccount | None) -> ReadinessOut:
    settings = get_settings()
    reasons: list[str] = []
    if account is None or account.wallet_status != "CONNECTED":
        reasons.append("Wallet is not connected.")
    if not settings.live_trading_enabled:
        reasons.append("Live trading is disabled by the operator.")
    if not settings.web3_configured:
        reasons.append("Binance Web3 API credentials are not configured.")
    if account is None or not account.auto_trading_enabled:
        reasons.append("Auto trading is disabled.")
    return ReadinessOut(ready=not reasons, reasons=reasons)


def config_view() -> TradingConfigOut:
    settings = get_settings()
    return TradingConfigOut(
        buy_amount_sol=Decimal(str(settings.buy_amount_sol)),
        max_slippage_percent=Decimal(str(settings.max_slippage_percent)),
        max_price_impact_percent=Decimal(str(settings.max_price_impact_percent)),
        rule_version=settings.rule_version,
        chain_id=settings.solana_chain_id,
    )


def status(db: Session, user_id: str) -> TradingStatusOut:
    settings = get_settings()
    account = repo.get_account(db, user_id)
    ready = readiness(account)
    return TradingStatusOut(
        bot_status="ACTIVE" if ready.ready else "INACTIVE",
        auto_trading_enabled=bool(
            account and account.auto_trading_enabled and account.wallet_status == "CONNECTED"
        ),
        wallet=wallet_view(user_id, account) if account else None,
        readiness=ready,
        config=config_view(),
        summary=repo.summary_counts(db, user_id),
        live_trading_enabled=settings.live_trading_enabled,
        web3_configured=settings.web3_configured,
    )


def set_trading(db: Session, user_id: str, enabled: bool) -> TradingStatusOut:
    account = repo.get_account(db, user_id)
    if account is None or account.wallet_status != "CONNECTED":
        raise ConflictError("Connect and verify a wallet before changing trading state.")
    repo.set_auto_trading(db, account, enabled)
    return status(db, user_id)


def list_executions(
    db: Session,
    user_id: str,
    status_filter: str | None,
    token: str | None,
    start_date: datetime | None,
    end_date: datetime | None,
    offset: int,
    limit: int,
) -> tuple[list[ExecutionOut], int]:
    if status_filter and status_filter not in STATUSES:
        raise ValidationError("Unknown execution status filter.")
    rows, total = repo.list_executions(
        db, user_id, status_filter, token, start_date, end_date, offset, limit
    )
    return [ExecutionOut.model_validate(row) for row in rows], total


def get_execution(db: Session, user_id: str, execution_id: str) -> ExecutionDetailOut:
    execution = repo.get_execution(db, execution_id)
    if execution is None or execution.user_id != user_id:
        raise ResourceNotFoundError("Execution not found.")
    verification = get_by_execution(db, execution.id)
    return ExecutionDetailOut(
        **ExecutionOut.model_validate(execution).model_dump(),
        verification=VerificationOut.model_validate(verification) if verification else None,
    )


def _lamports(amount: Decimal) -> int:
    return int((amount * Decimal(1_000_000_000)).to_integral_value())


def _quote_id(route: dict[str, Any]) -> str | None:
    for key in ("quoteId", "quote_id", "id"):
        value = route.get(key)
        if isinstance(value, str) and value:
            return value
    return None


def _tx_hash(payload: dict[str, Any]) -> str | None:
    for key in ("txHash", "txId", "signature", "transactionHash", "hash"):
        value = payload.get(key)
        if isinstance(value, str) and value:
            return value
    data = payload.get("data")
    if isinstance(data, dict):
        return _tx_hash(data)
    return None


async def approve_execution(
    db: Session,
    user_id: str,
    execution_id: str,
    approval_token: str | None,
    signed_transaction: str | None,
) -> ApprovalOut:
    settings = get_settings()
    execution = repo.get_execution(db, execution_id)
    if execution is None or execution.user_id != user_id:
        raise ResourceNotFoundError("Execution not found.")
    if execution.status in {"SUCCESS", "FAILED", "EXPIRED"}:
        raise ConflictError("This execution has already finished.")
    account = repo.get_account(db, user_id)
    if account is None or account.wallet_status != "CONNECTED":
        raise ConflictError("Connect a verified wallet before approving a trade.")
    if account.wallet_address != execution.wallet_address:
        raise ConflictError("The connected wallet does not match this execution.")

    if signed_transaction:
        return await _broadcast(db, execution, user_id, approval_token, signed_transaction)
    return await _prepare(db, execution, account, settings)


async def _prepare(
    db: Session,
    execution: TradeExecution,
    account: UserTradingAccount,
    settings: Any,
) -> ApprovalOut:
    if not settings.live_trading_enabled:
        raise ServiceUnavailableError("Live trading is disabled by the operator.")
    if not settings.web3_configured:
        raise ServiceUnavailableError("Binance Web3 API credentials are not configured.")
    if execution.evaluation_id:
        evaluation = get_evaluation(db, execution.evaluation_id)
        if evaluation is None or evaluation.decision != "QUALIFIED":
            raise ConflictError("This token no longer has a qualified 7T evaluation.")
        if evaluation.expires_at <= datetime.now(UTC):
            repo.update_execution(
                db, execution, {"status": "EXPIRED", "failure_reason": "Evaluation expired."}
            )
            raise ConflictError("The token evaluation has expired.")

    rpc = SolanaRPC()
    web3 = BinanceWeb3Client()
    lamports = _lamports(execution.buy_amount_sol)
    balance = await rpc.get_balance(account.wallet_address)
    if balance < lamports:
        raise ConflictError("Wallet SOL balance is insufficient for this trade.")
    try:
        routes = await web3.quote(
            settings.solana_native_mint, execution.token_address, lamports, account.wallet_address
        )
        if not routes:
            raise ConflictError("No swap route is currently available for this token.")
        route = max(routes, key=lambda item: float(item.get("toTokenAmount") or 0))
        if route.get("isHoneyPot") is True:
            raise ConflictError("The swap route is flagged as a honeypot.")
        impact = float(route.get("priceImpactPercent") or 0)
        if abs(impact) > settings.max_price_impact_percent:
            raise ConflictError("Swap price impact exceeds the 7T safety limit.")
        quote_id = _quote_id(route)
        if not quote_id:
            raise ConflictError("The swap quote did not include a quote identifier.")
        swap = await web3.swap(
            quote_id,
            settings.solana_native_mint,
            execution.token_address,
            lamports,
            account.wallet_address,
            settings.max_slippage_percent,
        )
    except Web3APIError as exc:
        raise ServiceUnavailableError(
            f"Binance Web3 swap preparation failed: {exc.message}"
        ) from exc
    unsigned = extract_unsigned_transaction(swap)
    if not unsigned:
        raise ServiceUnavailableError("Binance Web3 did not return a signable transaction.")
    expires_at = datetime.now(UTC) + timedelta(seconds=settings.approval_token_ttl_seconds)
    repo.update_execution(
        db,
        execution,
        {
            "status": "AWAITING_SIGNATURE",
            "quote_id": quote_id,
            "expected_token_amount": repo.to_decimal(route.get("toTokenAmount")),
            "price_impact_percent": repo.to_decimal(route.get("priceImpactPercent")),
            "approval_expires_at": expires_at,
            "failure_reason": None,
        },
    )
    token = issue_approval_token(
        execution.id,
        execution.user_id,
        settings.approval_secret,
        settings.approval_token_ttl_seconds,
    )
    return ApprovalOut(
        execution=ExecutionOut.model_validate(execution),
        unsigned_transaction=unsigned,
        approval_token=token,
        message="Sign this transaction in your wallet, then submit the signed transaction.",
    )


async def _broadcast(
    db: Session,
    execution: TradeExecution,
    user_id: str,
    approval_token: str | None,
    signed_transaction: str,
) -> ApprovalOut:
    settings = get_settings()
    if execution.status != "AWAITING_SIGNATURE":
        raise ConflictError("Prepare a swap before submitting a signed transaction.")
    if not approval_token or not verify_approval_token(
        approval_token, execution.id, user_id, settings.approval_secret
    ):
        raise ValidationError("Approval token is invalid or expired.")
    if execution.approval_expires_at and execution.approval_expires_at <= datetime.now(UTC):
        raise ConflictError("The approval window has expired. Prepare the swap again.")
    try:
        payload = await BinanceWeb3Client().broadcast(signed_transaction, execution.wallet_address)
    except Web3APIError as exc:
        repo.add_attempt(db, execution, {"status": "FAILED", "error_message": exc.message})
        repo.update_execution(
            db,
            execution,
            {"status": "FAILED", "failure_reason": exc.message, "completed_at": datetime.now(UTC)},
        )
        raise ApiError(
            502, "BROADCAST_FAILED", f"Transaction broadcast failed: {exc.message}"
        ) from exc
    signature = _tx_hash(payload)
    if not signature:
        repo.add_attempt(
            db, execution, {"status": "FAILED", "error_message": "Missing transaction signature."}
        )
        repo.update_execution(
            db,
            execution,
            {
                "status": "FAILED",
                "failure_reason": "Broadcast returned no signature.",
                "completed_at": datetime.now(UTC),
            },
        )
        raise ApiError(502, "BROADCAST_FAILED", "Broadcast returned no transaction signature.")
    repo.add_attempt(
        db,
        execution,
        {
            "status": "BROADCASTED",
            "transaction_signature": signature,
            "broadcasted_at": datetime.now(UTC),
            "quote_id": execution.quote_id,
        },
    )
    repo.update_execution(
        db,
        execution,
        {"status": "PROCESSING", "started_at": datetime.now(UTC), "failure_reason": None},
    )
    try:
        await start_workflow(
            "TransactionMonitorWorkflow",
            {"execution_id": execution.id, "signature": signature},
            f"dex-monitor-{execution.id}",
        )
    except Exception:
        pass
    return ApprovalOut(
        execution=ExecutionOut.model_validate(execution),
        transaction_signature=signature,
        message="Transaction submitted. Blockchain verification is in progress.",
    )


def list_discoveries(
    db: Session,
    decision: str | None,
    token: str | None,
    offset: int,
    limit: int,
) -> tuple[list[DiscoveryOut], int]:
    if decision and decision not in {"QUALIFIED", "REJECTED", "PENDING"}:
        raise ValidationError("Unknown discovery decision filter.")
    rows, total = list_evaluations(db, decision, token, offset, limit)
    return [DiscoveryOut.model_validate(row) for row in rows], total
