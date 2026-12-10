import uuid_utils
from sqlalchemy.ext.asyncio import AsyncSession

from lab_reserve.common.api_code import CommonApiCode
from lab_reserve.common.enums import AccountRole, AccountType
from lab_reserve.common.exception import BusinessException
from lab_reserve.common.utils.time_utils import utc_now
from lab_reserve.core.config import settings
from lab_reserve.core.security import create_access_token, create_refresh_token, decode_token
from lab_reserve.modules.auth.constants import AuthApiCode
from lab_reserve.modules.auth.models import AuthSession
from lab_reserve.modules.auth.repository import AuthSessionRepository
from lab_reserve.modules.auth.schemas import TokenResponse
from lab_reserve.modules.user.models import UserAccount


class AuthSessionService:
    def __init__(self, session: AsyncSession) -> None:
        """初始化数据库会话与认证会话仓储"""
        self._session = session
        self._auth_session_repo = AuthSessionRepository(session)

    async def issueTokens(self, account: UserAccount) -> TokenResponse:
        """为指定账户签发访问令牌与刷新令牌并创建持久化会话"""
        # 生成会话标识并解析账户类型与角色
        session_id = uuid_utils.uuid7().hex
        account_type = AccountType(account.account_type)
        role = AccountRole(account.role)

        # 生成访问令牌与刷新令牌
        access_token = create_access_token(
            account_id=account.id, account_type=account_type, role=role
        )
        refresh_token = create_refresh_token(
            account_id=account.id, account_type=account_type, role=role, sid=session_id
        )

        # 持久化认证会话记录
        auth_session = AuthSession(
            id=session_id,
            account_id=account.id,
            refresh_jti=refresh_token.jti,
            expires_at=refresh_token.expires_at,
        )
        await self._auth_session_repo.create(auth_session)

        # 返回令牌响应
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token.token,
            expires_in=settings.JWT_ACCESS_EXPIRE_MINUTES * 60,
        )

    async def verify_refresh_token(
        self,
        refresh_token: str,
        *,
        expected_account_type: AccountType,
        allow_revoked: bool = False,
    ) -> tuple[int, AuthSession]:
        """校验刷新令牌合法性并返回账户标识与认证会话"""
        # 解码刷新令牌载荷
        payload = decode_token(refresh_token, expected_type="refresh")

        # 校验令牌所属账号大类是否匹配当前入口
        if payload.account_type != expected_account_type:
            raise BusinessException(AuthApiCode.PORTAL_ACCESS_DENIED)

        # 解析账户标识
        try:
            account_id = int(payload.sub)
        except ValueError:
            raise BusinessException(CommonApiCode.UNAUTHORIZED, "无效的登录凭证") from None

        # 校验会话标识是否存在
        session_id = payload.sid
        if session_id is None:
            raise BusinessException(CommonApiCode.UNAUTHORIZED, "无效的登录凭证")

        # 查询会话并校验账户归属
        auth_session = await self._auth_session_repo.get_by_id(session_id)
        if auth_session is None or auth_session.account_id != account_id:
            raise BusinessException(CommonApiCode.UNAUTHORIZED, "登录会话无效")

        # 检查会话吊销状态
        if auth_session.revoked_at is not None:
            if allow_revoked:
                return (account_id, auth_session)
            raise BusinessException(CommonApiCode.UNAUTHORIZED, "登录会话已失效")

        # 检查会话是否过期
        now = utc_now()
        if not allow_revoked and auth_session.expires_at <= now:
            raise BusinessException(CommonApiCode.UNAUTHORIZED, "登录会话已失效")

        # 校验令牌唯一标识防重放，异常时立即吊销会话
        if auth_session.refresh_jti != payload.jti:
            await self._auth_session_repo.revoke(auth_session, revoked_at=now)
            await self._session.commit()
            raise BusinessException(CommonApiCode.UNAUTHORIZED, "登录会话异常, 请重新登录")

        return (account_id, auth_session)

    async def rotate_tokens(self, auth_session: AuthSession, account: UserAccount) -> TokenResponse:
        """轮换访问令牌与刷新令牌并更新持久化会话"""

        # 解析账户类型、角色与当前会话标识
        account_type = AccountType(account.account_type)
        role = AccountRole(account.role)
        sid = auth_session.id

        # 生成新的访问令牌与刷新令牌
        access_token = create_access_token(
            account_id=account.id, account_type=account_type, role=role
        )
        refresh_token = create_refresh_token(
            account_id=account.id, account_type=account_type, role=role, sid=sid
        )

        # 原子条件更新会话中的刷新令牌标识与过期时间，防止并发重复轮换
        rotated = await self._auth_session_repo.rotate(
            auth_session.id,
            expected_refresh_jti=auth_session.refresh_jti,
            new_refresh_jti=refresh_token.jti,
            new_expires_at=refresh_token.expires_at,
            now=utc_now(),
        )
        if not rotated:
            raise BusinessException(CommonApiCode.UNAUTHORIZED, "登录会话已失效, 请重新登录")

        # 返回新令牌响应
        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token.token,
            expires_in=settings.JWT_ACCESS_EXPIRE_MINUTES * 60,
        )

    async def revoke(self, auth_session: AuthSession) -> None:
        """吊销指定认证会话"""
        await self._auth_session_repo.revoke(auth_session, revoked_at=utc_now())

    async def revoke_all_for_account(self, account_id: int) -> None:
        """吊销指定账户下的全部认证会话"""
        await self._auth_session_repo.revoke_all_by_account(account_id, revoked_at=utc_now())
