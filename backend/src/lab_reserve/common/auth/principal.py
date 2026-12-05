from dataclasses import dataclass
from typing import Self

from lab_reserve.common.auth.enums import AccountRole, AccountType, is_role_allowed
from lab_reserve.core.security import TokenPayload


@dataclass(frozen=True, slots=True)
class AuthPrincipal:
    account_id: int
    account_type: AccountType
    role: AccountRole

    @classmethod
    def of(cls, payload: TokenPayload) -> Self:
        # 从访问令牌声明构建无状态身份主体 并核验账号类型与角色归属关系
        if payload.account_type is None or payload.role is None:
            raise ValueError("令牌缺少身份声明")

        account_id = int(payload.sub)
        account_type = AccountType(payload.account_type)
        role = AccountRole(payload.role)
        if not is_role_allowed(account_type, role):
            raise ValueError("令牌中账号类型与角色不匹配")

        return cls(
            account_id=account_id,
            account_type=account_type,
            role=role,
        )
