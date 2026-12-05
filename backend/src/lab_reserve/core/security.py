import logging
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from typing import Any

import jwt
import uuid_utils
from jwt import InvalidTokenError
from pwdlib import PasswordHash

from lab_reserve.core.config import settings

logger = logging.getLogger(__name__)

_password_hasher = PasswordHash.recommended()


class TokenType(StrEnum):
    ACCESS = "access"
    REFRESH = "refresh"


class TokenError(Exception):
    def __init__(self, message: str) -> None:
        self.message = message
        super().__init__(message)


@dataclass(frozen=True, slots=True)
class IssuedToken:
    token: str
    jti: str
    expires_at: datetime


@dataclass(frozen=True, slots=True)
class TokenPayload:
    sub: str
    jti: str
    token_type: TokenType
    account_type: str | None
    role: str | None
    exp: datetime


def hash_password(plain_password: str) -> str:
    return _password_hasher.hash(plain_password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    return _password_hasher.verify(plain_password, password_hash)


def _issue_token(
    subject: str,
    token_type: TokenType,
    expires_delta: timedelta,
    *,
    account_type: str | None = None,
    role: str | None = None,
) -> IssuedToken:
    # 签发带 UUIDv7 唯一标识与用途声明的 JWT 令牌
    now = datetime.now(UTC)
    expires_at = now + expires_delta
    jti = str(uuid_utils.uuid7())

    payload: dict[str, Any] = {
        "sub": subject,
        "jti": jti,
        "type": token_type.value,
        "iat": now,
        "exp": expires_at,
    }
    if account_type is not None:
        payload["account_type"] = account_type
    if role is not None:
        payload["role"] = role

    encoded = jwt.encode(
        payload,
        settings.jwt_secret_key,
        algorithm=settings.jwt_algorithm,
    )
    return IssuedToken(token=encoded, jti=jti, expires_at=expires_at)


def create_access_token(account_id: int, account_type: str, role: str) -> IssuedToken:
    # 生成短期访问令牌 携带账号类型与角色声明
    return _issue_token(
        subject=str(account_id),
        token_type=TokenType.ACCESS,
        expires_delta=timedelta(minutes=settings.jwt_access_expire_minutes),
        account_type=account_type,
        role=role,
    )


def create_refresh_token(account_id: int) -> IssuedToken:
    # 生成长期刷新令牌 仅用于换发新的访问令牌
    return _issue_token(
        subject=str(account_id),
        token_type=TokenType.REFRESH,
        expires_delta=timedelta(days=settings.jwt_refresh_expire_days),
    )


def decode_token(token: str, expected_type: TokenType) -> TokenPayload:
    # 解析并校验 JWT 签名、有效期与预期令牌用途
    try:
        raw: dict[str, Any] = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
        )
    except InvalidTokenError as exc:
        logger.warning(
            "令牌解析失败 type=%s reason=%s",
            expected_type.value,
            exc.__class__.__name__,
        )
        raise TokenError("登录凭证无效或已过期") from exc

    raw_type = raw.get("type")
    sub = raw.get("sub")
    jti = raw.get("jti")
    exp = raw.get("exp")

    # 严格核对令牌用途与必要声明 防止混用刷新令牌与访问令牌
    if raw_type != expected_type.value or not isinstance(sub, str) or not isinstance(jti, str):
        logger.warning("令牌声明校验失败 expected=%s actual=%s", expected_type.value, raw_type)
        raise TokenError("登录凭证无效")

    if not isinstance(exp, (int, float)):
        logger.warning("令牌缺少有效过期时间 expected=%s", expected_type.value)
        raise TokenError("登录凭证无效")

    account_type = raw.get("account_type")
    role = raw.get("role")
    return TokenPayload(
        sub=sub,
        jti=jti,
        token_type=expected_type,
        account_type=account_type if isinstance(account_type, str) else None,
        role=role if isinstance(role, str) else None,
        exp=datetime.fromtimestamp(exp, tz=UTC),
    )
