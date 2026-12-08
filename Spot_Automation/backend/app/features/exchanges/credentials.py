from sqlalchemy.orm import Session

from app.core.config import Settings, get_settings
from app.core.encryption import decrypt_secret
from app.features.exchanges.repositories import ExchangeRepository
from app.infrastructure.binance.client import BinanceClient
from app.infrastructure.binance.errors import ExchangeError


def get_user_binance_client(
    db: Session, user_id: str, settings: Settings | None = None
) -> BinanceClient:
    repository = ExchangeRepository(db)
    connection = repository.get_valid_connection(user_id)
    if connection is None:
        raise ExchangeError("No valid exchange connection is available for this user.")
    provider = repository.get_provider(connection.provider_id)
    if provider is None or provider.name.casefold() != "binance":
        raise ExchangeError("The valid exchange connection is not Binance.")
    credential = repository.get_credential(connection.id)
    if credential is None:
        raise ExchangeError("No valid Binance credentials are available for this user.")
    try:
        api_key = decrypt_secret(credential.api_key_encrypted)
        api_secret = decrypt_secret(credential.api_secret_encrypted)
    except Exception as exc:
        raise ExchangeError("Binance credentials could not be decrypted.") from exc
    client_settings = (settings or get_settings()).model_copy(
        update={"binance_api_key": api_key, "binance_api_secret": api_secret}
    )
    return BinanceClient(client_settings)
