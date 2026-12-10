from datetime import datetime
from typing import Any, cast

from sqlalchemy import update
from sqlalchemy.engine import CursorResult
from sqlalchemy.ext.asyncio import AsyncSession

from lab_reserve.modules.auth.models import AuthSession


class AuthSessionRepository:
    def __init__(self, session: AsyncSession) -> None:
        """初始化认证会话仓储"""
        self._session = session

    async def get_by_id(self, id: str) -> AuthSession | None:
        """根据会话 ID 查询认证会话"""
        return await self._session.get(AuthSession, id)

    async def create(self, auth_session: AuthSession) -> AuthSession:
        """新增认证会话"""
        self._session.add(auth_session)
        # 刷新至数据库但不提交事务
        await self._session.flush()
        return auth_session

    async def rotate(
        self,
        session_id: str,
        *,
        expected_refresh_jti: str,
        new_refresh_jti: str,
        new_expires_at: datetime,
        now: datetime,
    ) -> bool:
        """原子条件轮换刷新令牌并延长会话过期时间"""
        stmt = (
            update(AuthSession)
            .where(
                AuthSession.id == session_id,
                AuthSession.refresh_jti == expected_refresh_jti,
                AuthSession.revoked_at.is_(None),
                AuthSession.expires_at > now,
            )
            .values(
                refresh_jti=new_refresh_jti,
                expires_at=new_expires_at,
                updated_at=now,
            )
        )
        result = cast(CursorResult[Any], await self._session.execute(stmt))
        return result.rowcount == 1

    async def revoke(self, auth_session: AuthSession, *, revoked_at: datetime) -> AuthSession:
        """吊销单个认证会话"""
        auth_session.revoked_at = revoked_at
        await self._session.flush()
        return auth_session

    async def revoke_all_by_account(self, account_id: int, *, revoked_at: datetime) -> None:
        """批量吊销指定账号下所有有效会话"""
        # 仅更新尚未吊销的记录并同步更新时间
        stmt = (
            update(AuthSession)
            .where(
                AuthSession.account_id == account_id,
                AuthSession.revoked_at.is_(None),
            )
            .values(revoked_at=revoked_at, updated_at=revoked_at)
        )
        await self._session.execute(stmt)
