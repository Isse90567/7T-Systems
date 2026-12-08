from sqlalchemy.orm import Session

from app.core.errors import ForbiddenError, ResourceNotFoundError
from app.core.security import UserContext
from app.features.admin.schemas import (
    AdminUserDetailSchema,
    AdminUserListItem,
    PlatformMonitoringOut,
    RoleAssignmentRequest,
    RoleAssignmentResponse,
    UserAccessSchema,
)
from app.features.automation.repositories import AutomationRepository
from app.features.users.repositories import UserRepository


class AdminService:
    def __init__(self, db: Session) -> None:
        self.repo = UserRepository(db)

    def list_users(
        self, search: str | None, status: str | None, offset: int, limit: int
    ) -> tuple[list[AdminUserListItem], int]:
        rows, total = self.repo.list_users(search, status, offset, limit)
        items = []
        for profile, account in rows:
            role_record = self.repo.get_role(profile.user_id)
            items.append(
                AdminUserListItem(
                    user_id=profile.user_id,
                    full_name=profile.full_name,
                    email=None,
                    account_status=account.account_status,
                    role=role_record.role if role_record else "TRADER",
                )
            )
        return items, total

    def get_user_detail(self, user_id: str) -> AdminUserDetailSchema:
        profile = self.repo.get_profile(user_id)
        account = self.repo.get_account(user_id)
        if profile is None or account is None:
            raise ResourceNotFoundError("User not found.")
        role_record = self.repo.get_role(user_id)
        return AdminUserDetailSchema(
            user_id=profile.user_id,
            full_name=profile.full_name,
            email=None,
            phone=profile.phone,
            account_status=account.account_status,
            role=role_record.role if role_record else "TRADER",
            created_at=profile.created_at,
        )

    def get_user_access(self, user_id: str) -> UserAccessSchema:
        account = self.repo.get_account(user_id)
        if account is None:
            raise ResourceNotFoundError("User account not found.")
        role_record = self.repo.get_role(user_id)
        role = role_record.role if role_record else "TRADER"
        if role == "ADMIN":
            permissions = ["admin:users:read", "admin:users:write", "platform:monitor"]
        else:
            permissions = ["account:read", "account:write", "trading:read", "trading:execute"]
        return UserAccessSchema(
            user_id=user_id,
            role=role,
            account_status=account.account_status,
            permissions=permissions,
        )

    def assign_role(
        self, admin: UserContext, target_user_id: str, payload: RoleAssignmentRequest
    ) -> RoleAssignmentResponse:
        if admin.user_id == target_user_id:
            raise ForbiddenError("Users cannot change their own role.")
        account = self.repo.get_account(target_user_id)
        profile = self.repo.get_profile(target_user_id)
        if account is None and profile is None:
            raise ResourceNotFoundError("User not found.")
        current = self.repo.get_role(target_user_id)
        old_value = {"role": current.role} if current else None
        self.repo.upsert_role(target_user_id, payload.role, admin.user_id)
        self.repo.add_log(
            admin.user_id,
            target_user_id,
            "ROLE_ASSIGNED",
            old_value,
            {"role": payload.role},
        )
        return RoleAssignmentResponse(
            user_id=target_user_id, role=payload.role, assigned_by=admin.user_id
        )

    def platform_monitoring(self) -> PlatformMonitoringOut:
        return PlatformMonitoringOut(**AutomationRepository(self.repo.db).platform_counts())
