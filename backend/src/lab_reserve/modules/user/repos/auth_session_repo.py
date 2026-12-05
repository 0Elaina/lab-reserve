from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from lab_reserve.modules.user.models import AuthSession


class AuthSessionRepo:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def create(self, auth_session: AuthSession) -> AuthSession:
        self._session.add(auth_session)
        await self._session.flush()
        return auth_session

    async def get_by_jti(self, refresh_jti: str) -> AuthSession | None:
        stmt = select(AuthSession).where(AuthSession.refresh_jti == refresh_jti)
        return await self._session.scalar(stmt)

    async def revoke_by_jti(self, refresh_jti: str, revoked_at: datetime) -> None:
        # 仅撤销尚未失效的认证会话记录 保证登出操作幂等
        stmt = (
            update(AuthSession)
            .where(
                AuthSession.refresh_jti == refresh_jti,
                AuthSession.revoked_at.is_(None),
            )
            .values(revoked_at=revoked_at, updated_at=revoked_at)
        )
        await self._session.execute(stmt)

    async def revoke_all_by_accounts(
        self,
        account_ids: Sequence[int],
        revoked_at: datetime,
    ) -> None:
        # 单条集合 UPDATE 吊销一个或多个账号的全部在线认证会话
        stmt = (
            update(AuthSession)
            .where(
                AuthSession.account_id.in_(account_ids),
                AuthSession.revoked_at.is_(None),
            )
            .values(revoked_at=revoked_at, updated_at=revoked_at)
        )
        await self._session.execute(stmt)
