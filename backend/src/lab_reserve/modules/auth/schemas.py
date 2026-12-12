from typing import Annotated, Self

from pydantic import BaseModel, Field, StringConstraints

from lab_reserve.common.constants import PasswordRule, UsernameRule
from lab_reserve.common.enums import AccountRole, AccountType
from lab_reserve.core.storage.service import storage_service
from lab_reserve.modules.user.models import UserAccount


class RegisterRequest(BaseModel):
    username: str = Field(
        min_length=UsernameRule.MIN_LENGTH,
        max_length=UsernameRule.MAX_LENGTH,
        pattern=UsernameRule.PATTERN,
    )
    password: str = Field(
        min_length=PasswordRule.MIN_LENGTH,
        max_length=PasswordRule.MAX_LENGTH,
        pattern=PasswordRule.PATTERN,
    )


class LoginRequest(BaseModel):
    username: Annotated[
        str,
        StringConstraints(strip_whitespace=True, min_length=1, max_length=64),
    ]
    password: str = Field(min_length=1, max_length=PasswordRule.MAX_LENGTH)


class RefreshTokenRequest(BaseModel):
    refresh_token: Annotated[str, StringConstraints(strip_whitespace=True, min_length=1)]


class ChangePasswordRequest(BaseModel):
    old_password: str = Field(min_length=1, max_length=PasswordRule.MAX_LENGTH)
    new_password: str = Field(
        min_length=PasswordRule.MIN_LENGTH,
        max_length=PasswordRule.MAX_LENGTH,
        pattern=PasswordRule.PATTERN,
    )


class AuthAccountInfo(BaseModel):
    id: str
    username: str
    nickname: str
    avatar_url: str | None = None
    account_type: AccountType
    role: AccountRole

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
            account_type=AccountType(account.account_type),
            role=AccountRole(account.role),
        )


class AuthResponse(BaseModel):
    access_token: str
    refresh_token: str
    expires_in: int
    account: AuthAccountInfo


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    expires_in: int
