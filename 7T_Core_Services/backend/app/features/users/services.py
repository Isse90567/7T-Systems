from datetime import UTC, datetime
from typing import Any

from sqlalchemy.orm import Session

from app.core.errors import ResourceResourceNotFoundError, ValidationError
from app.core.security import UserContext, require_own_or_admin
from app.features.users.models import UserAccount, UserProfile
from app.features.users.repositories import UserRepository
from app.features.users.schemas import (
    AccountDeletionResponse,
    AccountResponse,
    AccountStatusResponse,
    AccountStatusUpdateRequest,
    NotificationPreferencesSchema,
    PreferencesResponse,
    PreferencesUpdateRequest,
    ProfileResponse,
    ProfileUpdateRequest,
    UserDetailResponse,
    UserListItem,
)


class UserService:
    def __init__(self, db: Session) -> None:
        self.repo = UserRepository(db)

    def get_profile(self, user_id: str) -> ProfileResponse:
        return self._profile_schema(self.repo.get_or_create_profile(user_id))

    def update_profile(self, user_id: str, payload: ProfileUpdateRequest) -> ProfileResponse:
        profile = self.repo.get_or_create_profile(user_id)
        if payload.full_name is not None:
            profile.full_name = payload.full_name
        if payload.phone is not None:
            profile.phone = payload.phone
        if payload.profile_picture is not None:
            profile.profile_picture = payload.profile_picture
        return self._profile_schema(self.repo.save(profile))

    def get_account(self, user_id: str) -> AccountResponse:
        return self._account_schema(self.repo.get_or_create_account(user_id))

    def set_account_status(
        self, user: UserContext, target_user_id: str, payload: AccountStatusUpdateRequest
    ) -> AccountStatusResponse:
        require_own_or_admin(user, target_user_id)
        account = self.repo.get_account(target_user_id)
        if account is None:
            raise ResourceResourceNotFoundError("User account not found.")
        old_value = {"account_status": account.account_status}
        account.account_status = payload.status
        if payload.status == "DELETED":
            account.deleted_at = datetime.now(UTC)
        self.repo.save(account)
        self.repo.add_log(
            user.user_id,
            target_user_id,
            "ACCOUNT_STATUS_CHANGED",
            old_value,
            {"account_status": payload.status},
        )
        return AccountStatusResponse(
            user_id=account.user_id,
            account_status=account.account_status,
            updated_at=account.updated_at,
        )

    def delete_user(self, user: UserContext, target_user_id: str) -> AccountDeletionResponse:
        require_own_or_admin(user, target_user_id)
        account = self.repo.get_account(target_user_id)
        if account is None:
            raise ResourceResourceNotFoundError("User account not found.")
        old_value = {"account_status": account.account_status}
        self.repo.mark_deleted(account)
        self.repo.add_log(
            user.user_id,
            target_user_id,
            "USER_DELETED",
            old_value,
            {"account_status": "DELETED"},
        )
        return AccountDeletionResponse(user_id=target_user_id, account_status="DELETED")

    def get_preferences(self, user_id: str) -> PreferencesResponse:
        return self._preferences_schema(self.repo.get_or_create_preferences(user_id))

    def update_preferences(
        self, user_id: str, payload: PreferencesUpdateRequest
    ) -> PreferencesResponse:
        preferences = self.repo.get_or_create_preferences(user_id)
        if payload.language is not None:
            preferences.language = payload.language
        if payload.timezone is not None:
            preferences.timezone = payload.timezone
        if payload.theme is not None:
            preferences.theme = payload.theme
        if payload.notifications is not None:
            preferences.notification_preferences = payload.notifications.model_dump()
        return self._preferences_schema(self.repo.save(preferences))

    def list_users(
        self, search: str | None, status: str | None, offset: int, limit: int
    ) -> tuple[list[UserListItem], int]:
        rows, total = self.repo.list_users(search, status, offset, limit)
        items = [
            UserListItem(
                user_id=profile.user_id,
                full_name=profile.full_name,
                email=None,
                account_status=account.account_status,
            )
            for profile, account in rows
        ]
        return items, total

    def get_user_detail(self, target_user_id: str) -> UserDetailResponse:
        profile = self.repo.get_profile(target_user_id)
        account = self.repo.get_account(target_user_id)
        if profile is None and account is None:
            raise ResourceResourceNotFoundError("User not found.")
        if profile is None or account is None:
            raise ValidationError("User records are incomplete.")
        return UserDetailResponse(
            user_id=profile.user_id,
            full_name=profile.full_name,
            email=None,
            phone=profile.phone,
            account_status=account.account_status,
            created_at=profile.created_at,
        )

    @staticmethod
    def _profile_schema(profile: UserProfile) -> ProfileResponse:
        return ProfileResponse(
            user_id=profile.user_id,
            full_name=profile.full_name,
            email=None,
            phone=profile.phone,
            profile_picture=profile.profile_picture,
        )

    @staticmethod
    def _account_schema(account: UserAccount) -> AccountResponse:
        return AccountResponse(
            user_id=account.user_id,
            account_status=account.account_status,
            created_at=account.created_at,
        )

    @staticmethod
    def _preferences_schema(preferences: Any) -> PreferencesResponse:
        return PreferencesResponse(
            language=preferences.language,
            timezone=preferences.timezone,
            theme=preferences.theme,
            notifications=NotificationPreferencesSchema(**preferences.notification_preferences),
        )
