from enum import StrEnum


class AccountType(StrEnum):
    USER = "user"
    ADMIN = "admin"


class AccountRole(StrEnum):
    USER = "user"
    ADMIN = "admin"


# 维护账号类型与允许角色的从属映射关系
ACCOUNT_TYPE_ROLES: dict[AccountType, frozenset[AccountRole]] = {
    AccountType.USER: frozenset({AccountRole.USER}),
    AccountType.ADMIN: frozenset({AccountRole.ADMIN}),
}


def get_roles_by_account_type(account_type: AccountType) -> frozenset[AccountRole]:
    return ACCOUNT_TYPE_ROLES[account_type]


def is_role_allowed(account_type: AccountType, role: AccountRole) -> bool:
    return role in ACCOUNT_TYPE_ROLES[account_type]
