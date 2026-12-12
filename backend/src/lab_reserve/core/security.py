from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from enum import StrEnum
from typing import Any, Literal

import jwt
import uuid_utils
from pwdlib import PasswordHash
from starlette.concurrency import run_in_threadpool

from lab_reserve.common.api_code import CommonApiCode
from lab_reserve.common.enums import AccountRole, AccountType
from lab_reserve.common.exception import BusinessException
from lab_reserve.core.config import settings

type TokenType = Literal["access", "refresh"]


class JwtClaim(StrEnum):
    SUB = "sub"
    ACCOUNT_TYPE = "account_type"
    ROLE = "role"
    TOKEN_TYPE = "token_type"
    SID = "sid"
    JTI = "jti"
    IAT = "iat"
    EXP = "exp"


_ACCESS_REQUIRED_CLAIMS: tuple[JwtClaim, ...] = (
    JwtClaim.SUB,
    JwtClaim.ACCOUNT_TYPE,
    JwtClaim.ROLE,
    JwtClaim.TOKEN_TYPE,
    JwtClaim.JTI,
    JwtClaim.IAT,
    JwtClaim.EXP,
)
_REFRESH_REQUIRED_CLAIMS: tuple[JwtClaim, ...] = (
    *_ACCESS_REQUIRED_CLAIMS,
    JwtClaim.SID,
)

_password_hash = PasswordHash.recommended()


@dataclass(frozen=True)
class TokenPayload:
    sub: str
    account_type: AccountType
    role: AccountRole
    token_type: TokenType
    jti: str
    iat: int
    exp: int
    sid: str | None = None


@dataclass(frozen=True)
class IssuedToken:
    token: str
    jti: str
    expires_at: datetime


def hash_password(plain_password: str) -> str:
    return _password_hash.hash(plain_password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    return _password_hash.verify(plain_password, password_hash)


async def hash_password_async(plain_password: str) -> str:
    return await run_in_threadpool(hash_password, plain_password)


async def verify_password_async(plain_password: str, password_hash: str) -> bool:
    return await run_in_threadpool(verify_password, plain_password, password_hash)


def _create_token(
    account_id: str | int,
    account_type: AccountType,
    role: AccountRole,
    token_type: TokenType,
    expires_delta: timedelta,
    *,
    sid: str | None = None,
) -> IssuedToken:
    now = datetime.now(UTC)
    expire = now + expires_delta
    jti = uuid_utils.uuid7().hex
    iat = int(now.timestamp())
    exp = int(expire.timestamp())
    payload: dict[str, Any] = {
        JwtClaim.SUB: str(account_id),
        JwtClaim.ACCOUNT_TYPE: account_type.value,
        JwtClaim.ROLE: role.value,
        JwtClaim.TOKEN_TYPE: token_type,
        JwtClaim.JTI: jti,
        JwtClaim.IAT: iat,
        JwtClaim.EXP: exp,
    }
    if sid is not None:
        payload[JwtClaim.SID] = sid
    token = jwt.encode(payload, settings.JWT_SECRET_KEY, algorithm=settings.JWT_ALGORITHM)
    return IssuedToken(
        token=token,
        jti=jti,
        expires_at=datetime.fromtimestamp(exp, tz=UTC),
    )


def create_access_token(
    account_id: str | int,
    account_type: AccountType,
    role: AccountRole,
) -> str:
    return _create_token(
        account_id=account_id,
        account_type=account_type,
        role=role,
        token_type="access",
        expires_delta=timedelta(minutes=settings.JWT_ACCESS_EXPIRE_MINUTES),
    ).token


def create_refresh_token(
    account_id: str | int,
    account_type: AccountType,
    role: AccountRole,
    sid: str,
) -> IssuedToken:
    return _create_token(
        account_id=account_id,
        account_type=account_type,
        role=role,
        token_type="refresh",
        expires_delta=timedelta(days=settings.JWT_REFRESH_EXPIRE_DAYS),
        sid=sid,
    )


def decode_token(token: str, expected_type: TokenType) -> TokenPayload:
    required_claims = (
        _REFRESH_REQUIRED_CLAIMS if expected_type == "refresh" else _ACCESS_REQUIRED_CLAIMS
    )
    try:
        raw = jwt.decode(
            token,
            settings.JWT_SECRET_KEY,
            algorithms=[settings.JWT_ALGORITHM],
            options={"require": [claim.value for claim in required_claims]},
        )
    except jwt.ExpiredSignatureError as exc:
        raise BusinessException(CommonApiCode.UNAUTHORIZED, "登录已过期") from exc
    except jwt.InvalidTokenError as exc:
        raise BusinessException(CommonApiCode.UNAUTHORIZED, "无效的登录凭证") from exc

    if raw.get(JwtClaim.TOKEN_TYPE) != expected_type:
        raise BusinessException(CommonApiCode.UNAUTHORIZED, "无效的令牌类型")

    sid: str | None = None
    if expected_type == "refresh":
        sid = str(raw[JwtClaim.SID]).strip()
        if not sid:
            raise BusinessException(CommonApiCode.UNAUTHORIZED, "无效的登录凭证")

    try:
        account_type = AccountType(str(raw[JwtClaim.ACCOUNT_TYPE]))
        role = AccountRole(str(raw[JwtClaim.ROLE]))
    except ValueError as exc:
        raise BusinessException(CommonApiCode.UNAUTHORIZED, "无效的登录凭证") from exc

    return TokenPayload(
        sub=str(raw[JwtClaim.SUB]),
        account_type=account_type,
        role=role,
        token_type=expected_type,
        jti=str(raw[JwtClaim.JTI]),
        iat=int(raw[JwtClaim.IAT]),
        exp=int(raw[JwtClaim.EXP]),
        sid=sid,
    )
