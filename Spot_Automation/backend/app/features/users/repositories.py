from datetime import UTC, datetime
from typing import Any

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.features.users.models import (
    UserAccount,
    UserManagementLog,
    UserPreference,
    UserProfile,
    UserRole,
)


class UserRepository:
    def __init__(self, db: Session) -> None:
        self.db = db

    def get_profile(self, user_id: str) -> UserProfile | None:
        return self.db.scalar(select(UserProfile).where(UserProfile.user_id == user_id))

    def get_account(self, user_id: str) -> UserAccount | None:
        return self.db.scalar(select(UserAccount).where(UserAccount.user_id == user_id))

    def get_preferences(self, user_id: str) -> UserPreference | None:
        return self.db.scalar(select(UserPreference).where(UserPreference.user_id == user_id))

    def get_role(self, user_id: str) -> UserRole | None:
        return self.db.scalar(select(UserRole).where(UserRole.user_id == user_id))

    def get_or_create_profile(self, user_id: str) -> UserProfile:
        profile = self.get_profile(user_id)
        if profile is None:
            profile = UserProfile(user_id=user_id, full_name="User")
            self.save(profile)
        return profile

    def get_or_create_account(self, user_id: str) -> UserAccount:
        account = self.get_account(user_id)
        if account is None:
            account = UserAccount(user_id=user_id, account_status="ACTIVE")
            self.save(account)
        return account

    def get_or_create_preferences(self, user_id: str) -> UserPreference:
        preferences = self.get_preferences(user_id)
        if preferences is None:
            preferences = UserPreference(user_id=user_id)
            self.save(preferences)
        return preferences

    def save(self, entity: Any) -> Any:
        self.db.add(entity)
        self.db.commit()
        self.db.refresh(entity)
        return entity

    def list_users(
        self, search: str | None, status: str | None, offset: int, limit: int
    ) -> tuple[list[tuple[UserProfile, UserAccount]], int]:
        conditions = []
        if search:
            term = f"%{search}%"
            conditions.append(
                or_(
                    UserProfile.full_name.ilike(term),
                    UserProfile.phone.ilike(term),
                    UserProfile.user_id.ilike(term),
                )
            )
        if status:
            conditions.append(UserAccount.account_status == status)

        join = UserProfile.user_id == UserAccount.user_id
        total = (
            self.db.scalar(
                select(func.count())
                .select_from(UserProfile)
                .join(UserAccount, join)
                .where(*conditions)
            )
            or 0
        )
        rows = self.db.execute(
            select(UserProfile, UserAccount)
            .join(UserAccount, join)
            .where(*conditions)
            .order_by(UserProfile.created_at.desc())
            .offset(offset)
            .limit(limit)
        ).all()
        return [(row[0], row[1]) for row in rows], total

    def add_log(
        self,
        admin_user_id: str,
        target_user_id: str,
        action: str,
        old_value: dict[str, Any] | None = None,
        new_value: dict[str, Any] | None = None,
    ) -> UserManagementLog:
        log = UserManagementLog(
            admin_user_id=admin_user_id,
            target_user_id=target_user_id,
            action=action,
            old_value=old_value,
            new_value=new_value,
        )
        return self.save(log)

    def mark_deleted(self, account: UserAccount) -> UserAccount:
        account.account_status = "DELETED"
        account.deleted_at = datetime.now(UTC)
        return self.save(account)

    def upsert_role(self, user_id: str, role: str, assigned_by: str) -> UserRole:
        role_record = self.get_role(user_id)
        if role_record is None:
            role_record = UserRole(user_id=user_id, role=role, assigned_by=assigned_by)
        else:
            role_record.role = role
            role_record.assigned_by = assigned_by
        return self.save(role_record)
