from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from typing import Any, Literal

import jwt
import uuid_utils
from pwdlib import PasswordHash

from lab_reserve.common.api_code import CommonApiCode
from lab_reserve.common.exception import BusinessException
from lab_reserve.core.config import settings

type TokenType = Literal["access", "refresh"]


class JwtClaim(StrEnum):
    SUB = "sub"
    ACCOUNT_TYPE = "account_type"
    ROLE = "role"
    TOKEN_TYPE = "token_type"
    JTI = "jti"
    IAT = "iat"
    EXP = "exp"


_password_hash = PasswordHash.recommended()


@dataclass(frozen=True)
class TokenPayload:
    sub: str
    account_type: str
    role: str
    token_type: TokenType
    jti: str
    iat: int
    exp: int


def hash_password(plain_password: str) -> str:
    return _password_hash.hash(plain_password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    return _password_hash.verify(plain_password, password_hash)


def _create_token(
    user_id: str | int,
    account_type: str,
    role: str,
    token_type: TokenType,
    expires_delta: timedelta,
) -> str:
    now = datetime.now(UTC)
    expire = now + expires_delta
    payload: dict[str, Any] = {
        JwtClaim.SUB: str(user_id),
        JwtClaim.ACCOUNT_TYPE: account_type,
        JwtClaim.ROLE: role,
        JwtClaim.TOKEN_TYPE: token_type,
        JwtClaim.JTI: uuid_utils.uuid7().hex,
        JwtClaim.IAT: int(now.timestamp()),
        JwtClaim.EXP: int(expire.timestamp()),
    }
    return jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)


def create_access_token(user_id: str | int, account_type: str, role: str) -> str:
    return _create_token(
        user_id=user_id,
        account_type=account_type,
        role=role,
        token_type="access",
        expires_delta=timedelta(minutes=settings.JWT_ACCESS_EXPIRE_MINUTES),
    )


def create_refresh_token(user_id: str | int, account_type: str, role: str) -> str:
    return _create_token(
        user_id=user_id,
        account_type=account_type,
        role=role,
        token_type="refresh",
        expires_delta=timedelta(days=settings.JWT_REFRESH_EXPIRE_DAYS),
    )


def decode_token(token: str, expected_type: TokenType) -> TokenPayload:
    try:
        raw = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
            options={"require": [claim.value for claim in JwtClaim]},
        )
    except jwt.ExpiredSignatureError as exc:
        raise BusinessException(CommonApiCode.UNAUTHORIZED, "登录已过期") from exc
    except jwt.InvalidTokenError as exc:
        raise BusinessException(CommonApiCode.UNAUTHORIZED, "无效的登录凭证") from exc

    if raw.get(JwtClaim.TOKEN_TYPE) != expected_type:
        raise BusinessException(CommonApiCode.UNAUTHORIZED, "无效的令牌类型")

    return TokenPayload(
        sub=str(raw[JwtClaim.SUB]),
        account_type=str(raw[JwtClaim.ACCOUNT_TYPE]),
        role=str(raw[JwtClaim.ROLE]),
        token_type=expected_type,
        jti=str(raw[JwtClaim.JTI]),
        iat=int(raw[JwtClaim.IAT]),
        exp=int(raw[JwtClaim.EXP]),
    )
