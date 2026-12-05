import logging
from typing import Annotated

from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from lab_reserve.common.auth.enums import AccountType
from lab_reserve.common.auth.principal import AuthPrincipal
from lab_reserve.common.web.exception import BusinessException
from lab_reserve.common.web.response import CommonApiCode
from lab_reserve.core.security import TokenError, TokenType, decode_token

logger = logging.getLogger(__name__)

_bearer_scheme = HTTPBearer(auto_error=False)


def get_current_principal(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer_scheme)],
) -> AuthPrincipal:
    # 无状态解析访问令牌并构建当前认证主体 不访问数据库
    if credentials is None or not credentials.credentials:
        raise BusinessException(CommonApiCode.UNAUTHORIZED)

    try:
        token_payload = decode_token(credentials.credentials, TokenType.ACCESS)
        return AuthPrincipal.of(token_payload)
    except (TokenError, ValueError) as exc:
        logger.warning("访问令牌身份解析失败 reason=%s", exc)
        raise BusinessException(CommonApiCode.UNAUTHORIZED) from exc


def require_admin(
    principal: Annotated[AuthPrincipal, Depends(get_current_principal)],
) -> AuthPrincipal:
    # 基于无状态认证主体校验管理端账号权限
    if principal.account_type is not AccountType.ADMIN:
        logger.warning("拦截非管理端账号访问管理接口 account_id=%s", principal.account_id)
        raise BusinessException(CommonApiCode.FORBIDDEN)
    return principal
