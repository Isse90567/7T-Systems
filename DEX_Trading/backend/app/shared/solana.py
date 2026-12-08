import base64
import hashlib
import hmac
import json
import time
from datetime import UTC, datetime
from typing import Any

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PublicKey

ALPHABET = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"
ALPHABET_INDEX = {char: index for index, char in enumerate(ALPHABET)}


class SolanaError(Exception):
    pass


def b58decode(value: str) -> bytes:
    number = 0
    for char in value:
        if char not in ALPHABET_INDEX:
            raise ValueError("Invalid base58 character.")
        number = number * 58 + ALPHABET_INDEX[char]
    raw = number.to_bytes((number.bit_length() + 7) // 8, "big") if number else b""
    leading = len(value) - len(value.lstrip("1"))
    return b"\x00" * leading + raw


def b58encode(value: bytes) -> str:
    number = int.from_bytes(value, "big")
    encoded = ""
    while number:
        number, remainder = divmod(number, 58)
        encoded = ALPHABET[remainder] + encoded
    leading = len(value) - len(value.lstrip(b"\x00"))
    return "1" * leading + (encoded or "")


def is_valid_pubkey(address: str) -> bool:
    try:
        return len(b58decode(address)) == 32
    except ValueError:
        return False


def verify_wallet_signature(address: str, message: str, signature_b64: str) -> bool:
    try:
        public_key = Ed25519PublicKey.from_public_bytes(b58decode(address))
        signature = base64.b64decode(signature_b64, validate=True)
        public_key.verify(signature, message.encode("utf-8"))
        return True
    except Exception:
        return False


def _b64url(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).decode("ascii").rstrip("=")


def _b64url_decode(value: str) -> bytes:
    padding = "=" * (-len(value) % 4)
    return base64.urlsafe_b64decode(value + padding)


def _sign(payload: dict[str, Any], secret: str) -> str:
    encoded = _b64url(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signature = hmac.new(secret.encode("utf-8"), encoded.encode("ascii"), hashlib.sha256).digest()
    return f"{encoded}.{_b64url(signature)}"


def _verify(token: str, secret: str) -> dict[str, Any] | None:
    try:
        encoded, signature = token.split(".", 1)
        expected = hmac.new(
            secret.encode("utf-8"), encoded.encode("ascii"), hashlib.sha256
        ).digest()
        if not hmac.compare_digest(expected, _b64url_decode(signature)):
            return None
        payload = json.loads(_b64url_decode(encoded))
        if int(payload.get("exp", 0)) < int(time.time()):
            return None
        return payload
    except Exception:
        return None


def wallet_challenge_message(user_id: str, wallet_address: str, nonce: str, expires_at: str) -> str:
    return (
        "7T DEX wallet connection\n"
        f"User: {user_id}\n"
        f"Wallet: {wallet_address}\n"
        f"Nonce: {nonce}\n"
        f"Expires: {expires_at}"
    )


def issue_wallet_challenge(
    user_id: str, wallet_address: str, secret: str, ttl: int
) -> dict[str, str]:
    expires = int(time.time()) + ttl
    expires_at = datetime.fromtimestamp(expires, UTC).isoformat()
    nonce = base64.urlsafe_b64encode(
        hashlib.sha256(f"{user_id}:{wallet_address}:{time.time_ns()}".encode()).digest()
    ).decode()[:24]
    message = wallet_challenge_message(user_id, wallet_address, nonce, expires_at)
    return {
        "message": message,
        "token": _sign(
            {
                "kind": "wallet",
                "user_id": user_id,
                "wallet_address": wallet_address,
                "nonce": nonce,
                "exp": expires,
            },
            secret,
        ),
    }


def verify_wallet_challenge(token: str, user_id: str, wallet_address: str, secret: str) -> bool:
    payload = _verify(token, secret)
    return bool(
        payload
        and payload.get("kind") == "wallet"
        and payload.get("user_id") == user_id
        and payload.get("wallet_address") == wallet_address
    )


def issue_approval_token(execution_id: str, user_id: str, secret: str, ttl: int) -> str:
    return _sign(
        {
            "kind": "approval",
            "execution_id": execution_id,
            "user_id": user_id,
            "exp": int(time.time()) + ttl,
        },
        secret,
    )


def verify_approval_token(token: str, execution_id: str, user_id: str, secret: str) -> bool:
    payload = _verify(token, secret)
    return bool(
        payload
        and payload.get("kind") == "approval"
        and payload.get("execution_id") == execution_id
        and payload.get("user_id") == user_id
    )


def parse_mint(data: bytes) -> dict[str, Any]:
    if len(data) < 82:
        raise SolanaError("Mint account data is too short.")
    mint_authority = None if int.from_bytes(data[0:4], "little") == 0 else b58encode(data[4:36])
    supply = int.from_bytes(data[36:44], "little")
    decimals = data[44]
    freeze_authority = (
        None if int.from_bytes(data[46:50], "little") == 0 else b58encode(data[50:82])
    )
    return {
        "mint_authority": mint_authority,
        "freeze_authority": freeze_authority,
        "supply": supply,
        "decimals": decimals,
    }
