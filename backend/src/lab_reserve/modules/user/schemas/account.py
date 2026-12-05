from datetime import datetime
from typing import Self

from pydantic import BaseModel, EmailStr, Field, field_validator

from lab_reserve.common.auth.enums import AccountRole, AccountType
from lab_reserve.common.utils.time_utils import ensure_utc
from lab_reserve.modules.user.constants import AccountPattern
from lab_reserve.modules.user.enums import AccountStatus
from lab_reserve.modules.user.models import UserAccount


class CreateAccountRequest(BaseModel):
    username: str = Field(pattern=AccountPattern.USERNAME)
    password: str = Field(pattern=AccountPattern.PASSWORD)
    nickname: str | None = Field(default=None, max_length=64)
    account_type: AccountType = AccountType.USER
    role: AccountRole = AccountRole.USER
    email: EmailStr | None = Field(default=None, max_length=120)
    phone: str | None = Field(default=None, max_length=20)

    @field_validator("nickname", "email", "phone", mode="before")
    @classmethod
    def normalize_optional_strings(cls, value: object) -> object:
        # 将空白可选字符串归一化为空
        if isinstance(value, str):
            stripped = value.strip()
            return stripped or None
        return value


class UpdateAccountProfileRequest(BaseModel):
    nickname: str | None = Field(default=None, min_length=1, max_length=64)
    email: EmailStr | None = Field(default=None, max_length=120)
    phone: str | None = Field(default=None, max_length=20)

    @field_validator("nickname", mode="before")
    @classmethod
    def strip_nickname(cls, value: object) -> object:
        # 去除昵称首尾空白 若显式传空串则交给长度校验拦截
        if isinstance(value, str):
            return value.strip()
        return value

    @field_validator("email", "phone", mode="before")
    @classmethod
    def normalize_optional_contact(cls, value: object) -> object:
        # 邮箱与手机号传入空白串时归一化为空 支持清空联系方式
        if isinstance(value, str):
            stripped = value.strip()
            return stripped or None
        return value


class ChangePasswordRequest(BaseModel):
    # 原密码仅要求非空 新密码按当前密码规则校验
    old_password: str = Field(min_length=1)
    new_password: str = Field(pattern=AccountPattern.PASSWORD)


class UpdateAccountStatusRequest(BaseModel):
    status: AccountStatus


class BatchUpdateAccountStatusRequest(BaseModel):
    account_ids: list[int] = Field(min_length=1, max_length=100)
    status: AccountStatus

    @field_validator("account_ids")
    @classmethod
    def validate_and_deduplicate_ids(cls, value: list[int]) -> list[int]:
        # 校验账号 ID 均为正整数并按原顺序去重
        unique_ids: list[int] = []
        seen: set[int] = set()
        for account_id in value:
            if account_id <= 0:
                raise ValueError("账号 ID 必须为正整数")
            if account_id not in seen:
                seen.add(account_id)
                unique_ids.append(account_id)
        return unique_ids


class BatchUpdateAccountStatusResponse(BaseModel):
    affected_count: int

    @classmethod
    def of(cls, affected_count: int) -> Self:
        return cls(affected_count=affected_count)


class AccountResponse(BaseModel):
    id: str
    username: str
    nickname: str
    avatar: str | None
    email: str | None
    phone: str | None
    account_type: AccountType
    role: AccountRole
    status: AccountStatus
    created_at: datetime
    updated_at: datetime

    @classmethod
    def of(cls, account: UserAccount) -> Self:
        # 显式将自增整型主键转换为字符串对外返回
        return cls(
            id=str(account.id),
            username=account.username,
            nickname=account.nickname,
            avatar=account.avatar,
            email=account.email,
            phone=account.phone,
            account_type=AccountType(account.account_type),
            role=AccountRole(account.role),
            status=AccountStatus(account.status),
            created_at=ensure_utc(account.created_at),
            updated_at=ensure_utc(account.updated_at),
        )
