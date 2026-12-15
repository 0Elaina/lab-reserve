from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from lab_reserve.common.api_code import CommonApiCode
from lab_reserve.common.enums import AccountRole, AccountType
from lab_reserve.common.exception import BusinessException
from lab_reserve.core.security import decode_token

_bearer_scheme = HTTPBearer(auto_error=False)


@dataclass(frozen=True)
class AuthContext:
    account_id: int
    account_type: AccountType
    role: AccountRole


async def get_auth_context(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer_scheme)],
) -> AuthContext:
    if credentials is None or not credentials.credentials:
        raise BusinessException(CommonApiCode.UNAUTHORIZED, "未提供登录凭证")

    payload = decode_token(credentials.credentials, expected_type="access")
    try:
        account_id = int(payload.sub)
    except ValueError as exc:
        raise BusinessException(CommonApiCode.UNAUTHORIZED, "无效的登录凭证") from exc

    return AuthContext(
        account_id=account_id,
        account_type=payload.account_type,
        role=payload.role,
    )


async def require_user(
    auth: Annotated[AuthContext, Depends(get_auth_context)],
) -> AuthContext:
    if auth.account_type != AccountType.USER:
        raise BusinessException(CommonApiCode.FORBIDDEN, "需要普通用户权限")
    return auth


async def require_admin(
    auth: Annotated[AuthContext, Depends(get_auth_context)],
) -> AuthContext:
    if auth.account_type != AccountType.ADMIN:
        raise BusinessException(CommonApiCode.FORBIDDEN, "需要管理员权限")
    return auth


def require_roles(
    *allowed_roles: AccountRole,
) -> Callable[[AuthContext], Awaitable[AuthContext]]:
    async def _check_role(
        auth: Annotated[AuthContext, Depends(get_auth_context)],
    ) -> AuthContext:
        if auth.role not in allowed_roles:
            raise BusinessException(CommonApiCode.FORBIDDEN, "当前角色无权执行此操作")
        return auth

    return _check_role
