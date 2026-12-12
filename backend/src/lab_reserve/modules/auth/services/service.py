from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from lab_reserve.common.api_code import CommonApiCode
from lab_reserve.common.enums import AccountRole, AccountType
from lab_reserve.common.exception import BusinessException
from lab_reserve.common.utils.time_utils import utc_now
from lab_reserve.core.security import hash_password_async, verify_password_async
from lab_reserve.modules.auth.constants import AuthApiCode
from lab_reserve.modules.auth.schemas import (
    AuthAccountInfo,
    AuthResponse,
    ChangePasswordRequest,
    LoginRequest,
    RefreshTokenRequest,
    RegisterRequest,
)
from lab_reserve.modules.auth.services.session_service import AuthSessionService
from lab_reserve.modules.user.enums import AccountStatus
from lab_reserve.modules.user.models import UserAccount
from lab_reserve.modules.user.repository import UserAccountRepository


class AuthService:
    def __init__(self, session: AsyncSession) -> None:
        """初始化数据库会话、用户仓储与认证会话服务"""
        self._session = session
        self._user_account_repo = UserAccountRepository(session)
        self._auth_session_service = AuthSessionService(session)

    async def register(self, request: RegisterRequest) -> AuthResponse:
        """注册新用户账户并签发登录令牌"""
        # 校验用户名是否已存在
        account = await self._user_account_repo.get_by_username(request.username)
        if account is not None:
            raise BusinessException(AuthApiCode.USERNAME_ALREADY_EXISTS)

        # 构建新用户账户实体（Argon2 哈希在线程池执行，避免阻塞事件循环）
        now = utc_now()
        password_hash = await hash_password_async(request.password)
        user_account = UserAccount(
            username=request.username,
            password_hash=password_hash,
            nickname=request.username,
            account_type=AccountType.USER,
            role=AccountRole.USER,
            status=AccountStatus.ACTIVE,
            last_login_at=now,
        )

        # 持久化账户并处理并发注册导致的唯一约束冲突
        try:
            await self._user_account_repo.create(user_account)
        except IntegrityError:
            await self._session.rollback()
            raise BusinessException(AuthApiCode.USERNAME_ALREADY_EXISTS) from None

        # 签发令牌并提交事务
        tokens = await self._auth_session_service.issueTokens(user_account)
        await self._session.commit()

        # 组装并返回认证响应
        return AuthResponse(
            access_token=tokens.access_token,
            refresh_token=tokens.refresh_token,
            expires_in=tokens.expires_in,
            account=AuthAccountInfo.of(user_account),
        )

    async def login(self, request: LoginRequest, *, account_type: AccountType) -> AuthResponse:
        """校验用户凭据与账户状态并签发登录令牌"""

        # 查询账户并在线程池校验密码，避免 Argon2 阻塞事件循环
        account = await self._user_account_repo.get_by_username(request.username)
        if account is None or not await verify_password_async(
            request.password, account.password_hash
        ):
            raise BusinessException(AuthApiCode.INVALID_CREDENTIALS)

        # 校验账户类型是否匹配当前登录入口
        if account.account_type != account_type:
            raise BusinessException(AuthApiCode.PORTAL_ACCESS_DENIED)

        # 校验账户是否处于启用状态
        if account.status != AccountStatus.ACTIVE:
            raise BusinessException(CommonApiCode.ACCOUNT_DISABLED)

        # 更新最后登录时间、签发令牌并提交事务
        account.last_login_at = utc_now()
        tokens = await self._auth_session_service.issueTokens(account)
        await self._session.commit()

        # 组装并返回认证响应
        return AuthResponse(
            access_token=tokens.access_token,
            refresh_token=tokens.refresh_token,
            expires_in=tokens.expires_in,
            account=AuthAccountInfo.of(account),
        )

    async def refresh(
        self,
        request: RefreshTokenRequest,
        *,
        account_type: AccountType,
    ) -> AuthResponse:
        """校验刷新令牌并轮换签发新的访问令牌与刷新令牌"""

        # 校验刷新令牌并获取账户标识与认证会话
        account_id, auth_session = await self._auth_session_service.verify_refresh_token(
            request.refresh_token,
            expected_account_type=account_type,
        )

        # 查询账户，不存在时吊销会话并拒绝刷新
        account = await self._user_account_repo.get_by_id(account_id)
        if account is None:
            await self._auth_session_service.revoke(auth_session)
            await self._session.commit()
            raise BusinessException(CommonApiCode.UNAUTHORIZED, "登录会话无效")

        # 校验最新账户大类是否仍匹配当前入口
        if account.account_type != account_type:
            await self._auth_session_service.revoke(auth_session)
            await self._session.commit()
            raise BusinessException(AuthApiCode.PORTAL_ACCESS_DENIED)

        # 校验账户状态，非启用状态时吊销会话并拒绝刷新
        if account.status != AccountStatus.ACTIVE:
            await self._auth_session_service.revoke(auth_session)
            await self._session.commit()
            raise BusinessException(CommonApiCode.ACCOUNT_DISABLED)

        # 轮换令牌并提交事务
        tokens = await self._auth_session_service.rotate_tokens(auth_session, account)
        await self._session.commit()

        # 组装并返回认证响应
        return AuthResponse(
            access_token=tokens.access_token,
            refresh_token=tokens.refresh_token,
            expires_in=tokens.expires_in,
            account=AuthAccountInfo.of(account),
        )

    async def logout(
        self,
        request: RefreshTokenRequest,
        *,
        account_type: AccountType,
    ) -> None:
        """注销当前登录会话并吊销对应刷新令牌"""

        # 校验刷新令牌并允许已吊销会话以保证登出幂等
        _, auth_session = await self._auth_session_service.verify_refresh_token(
            request.refresh_token,
            expected_account_type=account_type,
            allow_revoked=True,
        )
        # 会话已吊销时直接返回
        if auth_session.revoked_at is not None:
            return

        # 吊销当前会话并提交事务
        await self._auth_session_service.revoke(auth_session)
        await self._session.commit()

    async def change_password(
        self,
        account_id: int,
        request: ChangePasswordRequest,
        *,
        account_type: AccountType,
    ) -> None:
        """修改当前账号密码并吊销全部活跃会话"""
        account = await self._user_account_repo.get_by_id(account_id)
        if account is None:
            raise BusinessException(CommonApiCode.UNAUTHORIZED, "登录会话无效")

        if account.account_type != account_type:
            raise BusinessException(AuthApiCode.PORTAL_ACCESS_DENIED)

        if account.status != AccountStatus.ACTIVE:
            raise BusinessException(CommonApiCode.ACCOUNT_DISABLED)

        if not await verify_password_async(request.old_password, account.password_hash):
            raise BusinessException(AuthApiCode.INVALID_OLD_PASSWORD)

        if request.new_password == request.old_password:
            raise BusinessException(AuthApiCode.PASSWORD_UNCHANGED)

        account.password_hash = await hash_password_async(request.new_password)
        await self._auth_session_service.revoke_all_for_account(account.id)
        await self._session.commit()
