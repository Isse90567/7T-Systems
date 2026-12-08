import base64

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey

from app.shared.solana import (
    b58decode,
    b58encode,
    is_valid_pubkey,
    issue_approval_token,
    issue_wallet_challenge,
    verify_approval_token,
    verify_wallet_challenge,
    verify_wallet_signature,
)

SECRET = "test-secret"
WALLET = "4Nd1mBQtrMJVYVfKf2PJy9NZUZdTAsp7D4xWLs4gDB4T"


def test_base58_roundtrip() -> None:
    payload = bytes(range(32))
    assert b58decode(b58encode(payload)) == payload


def test_pubkey_validation() -> None:
    assert is_valid_pubkey(WALLET)
    assert not is_valid_pubkey("not-a-wallet")


def test_wallet_challenge_and_signature() -> None:
    challenge = issue_wallet_challenge("user-1", WALLET, SECRET, 300)
    assert verify_wallet_challenge(challenge["token"], "user-1", WALLET, SECRET)
    assert not verify_wallet_challenge(challenge["token"], "user-2", WALLET, SECRET)

    private = Ed25519PrivateKey.generate()
    public = b58encode(private.public_key().public_bytes_raw())
    message = challenge["message"]
    signature = base64.b64encode(private.sign(message.encode())).decode()
    assert verify_wallet_signature(public, message, signature)
    assert not verify_wallet_signature(public, message + "x", signature)


def test_approval_token_binding() -> None:
    token = issue_approval_token("exec-1", "user-1", SECRET, 300)
    assert verify_approval_token(token, "exec-1", "user-1", SECRET)
    assert not verify_approval_token(token, "exec-2", "user-1", SECRET)
    assert not verify_approval_token(token, "exec-1", "user-2", SECRET)
