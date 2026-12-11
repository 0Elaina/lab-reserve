from datetime import datetime
from typing import Self

from pydantic import BaseModel, EmailStr, Field, field_validator

from lab_reserve.common.constants import PasswordRule
from lab_reserve.common.enums import AccountRole, AccountType
from lab_reserve.core.storage.service import storage_service
from lab_reserve.modules.user.constants import UserProfileRule
from lab_reserve.modules.user.enums import AccountStatus
from lab_reserve.modules.user.models import UserAccount


class UserProfileResponse(BaseModel):
    id: str
    username: str
    nickname: str
    avatar_url: str | None = None
    email: str | None = None
    phone: str | None = None
    account_type: AccountType
    role: AccountRole
    status: AccountStatus
    last_login_at: datetime | None = None
    created_at: datetime

    @classmethod
    def of(cls, account: UserAccount) -> Self:
        avatar_url = (
            storage_service.build_url(account.avatar_key)
            if account.avatar_key is not None
            else None
        )
        return cls(
            id=str(account.id),
            username=account.username,
            nickname=account.nickname,
            avatar_url=avatar_url,
            email=account.email,
            phone=account.phone,
            account_type=AccountType(account.account_type),
            role=AccountRole(account.role),
            status=AccountStatus(account.status),
            last_login_at=account.last_login_at,
            created_at=account.created_at,
        )


class UpdateProfileRequest(BaseModel):
    nickname: str | None = Field(default=None, max_length=UserProfileRule.NICKNAME_MAX_LENGTH)
    avatar_key: str | None = Field(default=None, max_length=UserProfileRule.AVATAR_KEY_MAX_LENGTH)
    email: EmailStr | None = Field(default=None, max_length=UserProfileRule.EMAIL_MAX_LENGTH)
    phone: str | None = Field(default=None, pattern=UserProfileRule.PHONE_PATTERN)

    @field_validator("nickname", "avatar_key", "email", "phone", mode="before")
    @classmethod
    def _empty_str_to_none(cls, value: object) -> object:
        if isinstance(value, str):
            stripped = value.strip()
            return None if not stripped else stripped
        return value


class ChangePasswordRequest(BaseModel):
    old_password: str = Field(min_length=1, max_length=PasswordRule.MAX_LENGTH)
    new_password: str = Field(
        min_length=PasswordRule.MIN_LENGTH,
        max_length=PasswordRule.MAX_LENGTH,
        pattern=PasswordRule.PATTERN,
    )


class AdminUpdateUserStatusRequest(BaseModel):
    status: AccountStatus


class AdminResetPasswordRequest(BaseModel):
    new_password: str = Field(
        min_length=PasswordRule.MIN_LENGTH,
        max_length=PasswordRule.MAX_LENGTH,
        pattern=PasswordRule.PATTERN,
    )
