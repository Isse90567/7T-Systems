from cryptography.fernet import Fernet, InvalidToken

from app.core.config import get_settings
from app.core.errors import ServiceUnavailableError


def _fernet() -> Fernet:
    key = get_settings().encryption_key.encode()
    try:
        return Fernet(key)
    except ValueError as exc:
        raise ServiceUnavailableError("Credentials encryption key is not configured.") from exc


def encrypt_secret(value: str) -> str:
    return _fernet().encrypt(value.encode()).decode()


def decrypt_secret(value: str) -> str:
    try:
        return _fernet().decrypt(value.encode()).decode()
    except InvalidToken as exc:
        raise ServiceUnavailableError("Stored credential could not be decrypted.") from exc
