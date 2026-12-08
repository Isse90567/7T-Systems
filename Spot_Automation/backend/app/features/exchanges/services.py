from datetime import UTC, datetime

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.encryption import decrypt_secret, encrypt_secret
from app.core.errors import ResourceNotFoundError, ServiceUnavailableError, ValidationError
from app.core.security import UserContext, require_own_or_admin
from app.features.exchanges.models import ExchangeAccount, ExchangeCredential, ExchangeProvider
from app.features.exchanges.repositories import ExchangeRepository
from app.features.exchanges.schemas import (
    AccountCreateRequest,
    AccountSchema,
    AccountUpdateRequest,
    ConnectionHealthSchema,
    ConnectionStatusSchema,
    ConnectionTestSchema,
    CredentialRequest,
    CredentialStatusSchema,
    ProviderCreateRequest,
    ProviderSchema,
    ProviderStatusRequest,
    ProviderUpdateRequest,
)
from app.infrastructure.binance.client import BinanceClient
from app.infrastructure.binance.errors import ExchangeError


class ExchangeService:
    def __init__(self, db: Session) -> None:
        self.repo = ExchangeRepository(db)

    def list_providers(self) -> list[ProviderSchema]:
        return [self._provider_schema(provider) for provider in self.repo.list_providers()]

    def get_provider(self, provider_id: str) -> ProviderSchema:
        provider = self._get_provider_or_404(provider_id)
        return self._provider_schema(provider)

    def create_provider(self, payload: ProviderCreateRequest) -> ProviderSchema:
        provider = self.repo.save(ExchangeProvider(name=payload.name, status=payload.status))
        return self._provider_schema(provider)

    def update_provider(self, provider_id: str, payload: ProviderUpdateRequest) -> ProviderSchema:
        provider = self._get_provider_or_404(provider_id)
        if payload.name is not None:
            provider.name = payload.name
        self.repo.save(provider)
        return self._provider_schema(provider)

    def set_provider_status(
        self, provider_id: str, payload: ProviderStatusRequest
    ) -> ProviderSchema:
        provider = self._get_provider_or_404(provider_id)
        provider.status = payload.status
        self.repo.save(provider)
        return self._provider_schema(provider)

    def create_account(self, user: UserContext, payload: AccountCreateRequest) -> AccountSchema:
        provider = self._get_provider_or_404(payload.provider_id)
        if provider.status != "ACTIVE":
            raise ValidationError("Exchange provider is not active.")
        account = self.repo.save(
            ExchangeAccount(
                user_id=user.user_id,
                provider_id=provider.id,
                account_name=payload.account_name,
                connection_status="DISCONNECTED",
            )
        )
        return self._account_schema(account)

    def list_accounts(
        self,
        user: UserContext,
        status: str | None,
        provider_id: str | None,
        offset: int,
        limit: int,
    ) -> tuple[list[AccountSchema], int]:
        scope_user_id = None if user.role == "ADMIN" else user.user_id
        rows, total = self.repo.list_accounts(scope_user_id, status, provider_id, offset, limit)
        return [self._account_schema(row) for row in rows], total

    def get_account(self, user: UserContext, account_id: str) -> AccountSchema:
        return self._account_schema(self._owned_account(user, account_id))

    def update_account(
        self, user: UserContext, account_id: str, payload: AccountUpdateRequest
    ) -> AccountSchema:
        account = self._owned_account(user, account_id)
        account.account_name = payload.account_name
        return self._account_schema(self.repo.save(account))

    def delete_account(self, user: UserContext, account_id: str) -> AccountSchema:
        account = self._owned_account(user, account_id)
        self.repo.delete_credential(account.id)
        account.connection_status = "DISCONNECTED"
        return self._account_schema(self.repo.save(account))

    def save_credentials(
        self, user: UserContext, account_id: str, payload: CredentialRequest
    ) -> CredentialStatusSchema:
        account = self._owned_account(user, account_id)
        credential = self.repo.get_credential(account.id)
        if credential is None:
            credential = ExchangeCredential(
                account_id=account.id,
                api_key_encrypted=encrypt_secret(payload.api_key),
                api_secret_encrypted=encrypt_secret(payload.api_secret),
                credential_status="INVALID",
            )
        else:
            credential.api_key_encrypted = encrypt_secret(payload.api_key)
            credential.api_secret_encrypted = encrypt_secret(payload.api_secret)
            credential.credential_status = "INVALID"
            credential.last_validated_at = None
        self.repo.save(credential)
        return CredentialStatusSchema(
            credential_status=credential.credential_status,
            last_validated_at=credential.last_validated_at,
        )

    def credential_status(self, user: UserContext, account_id: str) -> CredentialStatusSchema:
        account = self._owned_account(user, account_id)
        credential = self.repo.get_credential(account.id)
        if credential is None:
            return CredentialStatusSchema(credential_status="MISSING")
        return CredentialStatusSchema(
            credential_status=credential.credential_status,
            last_validated_at=credential.last_validated_at,
        )

    def delete_credentials(self, user: UserContext, account_id: str) -> CredentialStatusSchema:
        account = self._owned_account(user, account_id)
        self.repo.delete_credential(account.id)
        account.connection_status = "DISCONNECTED"
        self.repo.save(account)
        return CredentialStatusSchema(credential_status="MISSING")

    def test_connection(self, user: UserContext, account_id: str) -> ConnectionTestSchema:
        account = self._owned_account(user, account_id)
        credential = self.repo.get_credential(account.id)
        if credential is None:
            raise ValidationError("Exchange credentials are not registered.")
        tested_at = datetime.now(UTC)
        try:
            api_key = decrypt_secret(credential.api_key_encrypted)
            api_secret = decrypt_secret(credential.api_secret_encrypted)
            settings = get_settings().model_copy(
                update={"binance_api_key": api_key, "binance_api_secret": api_secret}
            )
            BinanceClient(settings).available_usdt()
        except (ExchangeError, ServiceUnavailableError) as exc:
            account.connection_status = "ERROR"
            credential.credential_status = "INVALID"
            self.repo.save(account)
            self.repo.save(credential)
            self.repo.create_log(account.id, "ERROR", False, str(exc))
            raise ValidationError(f"Exchange connection failed: {exc}") from exc

        account.connection_status = "CONNECTED"
        credential.credential_status = "VALID"
        credential.last_validated_at = tested_at
        self.repo.save(account)
        self.repo.save(credential)
        self.repo.create_log(account.id, "CONNECTED", True, None)
        return ConnectionTestSchema(
            account_id=account.id,
            connection_status=account.connection_status,
            api_permissions_valid=True,
            tested_at=tested_at,
        )

    def connection_status(self, user: UserContext, account_id: str) -> ConnectionStatusSchema:
        account = self._owned_account(user, account_id)
        credential = self.repo.get_credential(account.id)
        return ConnectionStatusSchema(
            account_id=account.id,
            connection_status=account.connection_status,
            credential_status=credential.credential_status if credential else None,
            last_validated_at=credential.last_validated_at if credential else None,
        )

    def connection_health(self, user: UserContext, account_id: str) -> ConnectionHealthSchema:
        account = self._owned_account(user, account_id)
        last_log = self.repo.get_last_log(account.id)
        return ConnectionHealthSchema(
            account_id=account.id,
            connection_status=account.connection_status,
            healthy=account.connection_status == "CONNECTED"
            and bool(last_log and last_log.api_permissions_valid),
            last_tested_at=last_log.tested_at if last_log else None,
            error_details=last_log.error_details if last_log else None,
        )

    def _owned_account(self, user: UserContext, account_id: str) -> ExchangeAccount:
        account = self.repo.get_account(account_id)
        if account is None:
            raise ResourceNotFoundError("Exchange account not found.")
        require_own_or_admin(user, account.user_id)
        return account

    def _get_provider_or_404(self, provider_id: str) -> ExchangeProvider:
        provider = self.repo.get_provider(provider_id)
        if provider is None:
            raise ResourceNotFoundError("Exchange provider not found.")
        return provider

    @staticmethod
    def _provider_schema(provider: ExchangeProvider) -> ProviderSchema:
        return ProviderSchema(provider_id=provider.id, name=provider.name, status=provider.status)

    @staticmethod
    def _account_schema(account: ExchangeAccount) -> AccountSchema:
        return AccountSchema(
            account_id=account.id,
            provider_id=account.provider_id,
            account_name=account.account_name,
            connection_status=account.connection_status,
        )
