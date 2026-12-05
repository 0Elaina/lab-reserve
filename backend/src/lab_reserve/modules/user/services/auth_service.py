import logging

from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from lab_reserve.common.auth.enums import AccountRole, AccountType
from lab_reserve.common.utils.time_utils import ensure_utc, utc_now
from lab_reserve.common.web.exception import BusinessException
from lab_reserve.common.web.response import CommonApiCode
from lab_reserve.core.config import settings
from lab_reserve.core.security import (
    TokenError,
    TokenType,
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from lab_reserve.modules.user.constants import AccountApiCode
from lab_reserve.modules.user.enums import AccountStatus
from lab_reserve.modules.user.models import AuthSession, UserAccount
from lab_reserve.modules.user.repos.account_repo import AccountRepo
from lab_reserve.modules.user.repos.auth_session_repo import AuthSessionRepo
from lab_reserve.modules.user.schemas.auth import (
    IssuedTokens,
    LoginRequest,
    LoginResponse,
    RegisterRequest,
)

logger = logging.getLogger(__name__)


class AuthService:
    def __init__(
        self,
        session: AsyncSession,
        account_repo: AccountRepo,
        auth_session_repo: AuthSessionRepo,
    ) -> None:
        self._session = session
        self._account_repo = account_repo
        self._auth_session_repo = auth_session_repo

    async def _issue_tokens(self, account: UserAccount) -> IssuedTokens:
        # 成对签发访问令牌与刷新令牌 并将刷新令牌 jti 持久化到认证会话表
        access_issued = create_access_token(account.id, account.account_type, account.role)
        refresh_issued = create_refresh_token(account.id)

        auth_session = AuthSession(
            account_id=account.id,
            refresh_jti=refresh_issued.jti,
            expires_at=refresh_issued.expires_at,
        )
        await self._auth_session_repo.create(auth_session)
        await self._session.commit()

        return IssuedTokens.of(
            access_token=access_issued.token,
            refresh_token=refresh_issued.token,
            expires_in=settings.jwt_access_expire_minutes * 60,
        )

    async def register(self, payload: RegisterRequest) -> IssuedTokens:
        # 注册用户端账号并直接签发双令牌对
        existing = await self._account_repo.get_by_username(payload.username)
        if existing is not None:
            logger.warning("账号注册失败 用户名已存在 username=%s", payload.username)
            raise BusinessException(AccountApiCode.USERNAME_ALREADY_EXISTS)

        account = UserAccount(
            username=payload.username,
            password_hash=hash_password(payload.password),
            nickname=payload.nickname or payload.username,
            account_type=AccountType.USER.value,
            role=AccountRole.USER.value,
            status=AccountStatus.ACTIVE.value,
        )
        try:
            await self._account_repo.create(account)
            issued = await self._issue_tokens(account)
        except IntegrityError as exc:
            await self._session.rollback()
            logger.warning("账号注册并发冲突 username=%s", payload.username)
            raise BusinessException(AccountApiCode.USERNAME_ALREADY_EXISTS) from exc

        logger.info(
            "账号注册并签发登录态成功 account_id=%s username=%s",
            account.id,
            account.username,
        )
        return issued

    async def login(
        self,
        payload: LoginRequest,
        *,
        expected_account_type: AccountType,
    ) -> IssuedTokens:
        # 校验用户名密码、端归属与账号状态 通过后创建认证会话并签发双令牌对
        account = await self._account_repo.get_by_username(payload.username)
        if account is None or not verify_password(payload.password, account.password_hash):
            logger.warning("账号登录失败 凭证无效 username=%s", payload.username)
            raise BusinessException(AccountApiCode.INVALID_CREDENTIALS)

        if account.account_type != expected_account_type.value:
            logger.warning(
                "账号登录被拦截 账号类型与登录端不匹配 account_id=%s expected=%s actual=%s",
                account.id,
                expected_account_type.value,
                account.account_type,
            )
            raise BusinessException(CommonApiCode.FORBIDDEN, "当前账号无权登录该端")

        if account.status != AccountStatus.ACTIVE.value:
            logger.warning("账号登录被拦截 账号已禁用 account_id=%s", account.id)
            raise BusinessException(AccountApiCode.ACCOUNT_DISABLED)

        issued = await self._issue_tokens(account)
        logger.info(
            "账号登录成功 account_id=%s account_type=%s role=%s",
            account.id,
            account.account_type,
            account.role,
        )
        return issued

    async def refresh(
        self,
        refresh_token: str | None,
        *,
        expected_account_type: AccountType,
    ) -> LoginResponse:
        # 校验刷新令牌、有效认证会话与端归属后换发新的访问令牌
        if not refresh_token:
            logger.warning("刷新令牌失败 缺少刷新 Cookie")
            raise BusinessException(AccountApiCode.INVALID_REFRESH_TOKEN)

        try:
            token_payload = decode_token(refresh_token, TokenType.REFRESH)
        except TokenError as exc:
            raise BusinessException(AccountApiCode.INVALID_REFRESH_TOKEN) from exc

        auth_session = await self._auth_session_repo.get_by_jti(token_payload.jti)
        now = utc_now()
        if (
            auth_session is None
            or auth_session.revoked_at is not None
            or ensure_utc(auth_session.expires_at) <= now
            or str(auth_session.account_id) != token_payload.sub
        ):
            logger.warning("刷新令牌失败 认证会话不存在或已失效 jti=%s", token_payload.jti)
            raise BusinessException(AccountApiCode.INVALID_REFRESH_TOKEN)

        account = await self._account_repo.get_by_id(auth_session.account_id)
        if account is None or account.account_type != expected_account_type.value:
            logger.warning(
                "刷新令牌失败 账号不存在或端归属不匹配 account_id=%s expected=%s",
                auth_session.account_id,
                expected_account_type.value,
            )
            raise BusinessException(AccountApiCode.INVALID_REFRESH_TOKEN)

        if account.status != AccountStatus.ACTIVE.value:
            await self._auth_session_repo.revoke_by_jti(token_payload.jti, now)
            await self._session.commit()
            logger.warning("刷新令牌被拦截 账号已禁用 account_id=%s", account.id)
            raise BusinessException(AccountApiCode.ACCOUNT_DISABLED)

        access_issued = create_access_token(account.id, account.account_type, account.role)
        logger.info("刷新访问令牌成功 account_id=%s", account.id)
        return LoginResponse.of(
            access_token=access_issued.token,
            expires_in=settings.jwt_access_expire_minutes * 60,
        )

    async def logout(self, refresh_token: str | None) -> None:
        # 幂等撤销当前刷新令牌对应的认证会话
        if not refresh_token:
            return

        try:
            token_payload = decode_token(refresh_token, TokenType.REFRESH)
        except TokenError:
            return

        await self._auth_session_repo.revoke_by_jti(token_payload.jti, utc_now())
        await self._session.commit()
        logger.info(
            "账号登出并撤销认证会话成功 account_id=%s jti=%s",
            token_payload.sub,
            token_payload.jti,
        )

    async def ensure_initial_admin(self) -> None:
        # 启动时按环境变量幂等初始化首个管理端账号
        username = (settings.init_admin_username or "").strip()
        password = settings.init_admin_password or ""
        if not username or not password:
            return

        if await self._account_repo.exists_admin():
            return

        if await self._account_repo.get_by_username(username) is not None:
            logger.warning("初始化管理员跳过 用户名已被占用 username=%s", username)
            return

        admin = UserAccount(
            username=username,
            password_hash=hash_password(password),
            nickname=username,
            account_type=AccountType.ADMIN.value,
            role=AccountRole.ADMIN.value,
            status=AccountStatus.ACTIVE.value,
        )
        await self._account_repo.create(admin)
        await self._session.commit()
        logger.info(
            "初始化首个管理员账号成功 account_id=%s username=%s",
            admin.id,
            admin.username,
        )
