from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from lab_reserve.modules.user.models import UserAccount


class UserAccountRepository:
    def __init__(self, session: AsyncSession) -> None:
        """初始化用户账号仓储"""
        self._session = session

    async def get_by_id(self, id: int) -> UserAccount | None:
        """根据主键 ID 查询用户账号"""
        return await self._session.get(UserAccount, id)

    async def get_by_username(self, username: str) -> UserAccount | None:
        """根据用户名查询用户账号"""
        stmt = select(UserAccount).where(UserAccount.username == username)
        result = await self._session.execute(stmt)
        # 用户名唯一，仅返回单条记录或 None
        return result.scalar_one_or_none()

    async def create(self, account: UserAccount) -> UserAccount:
        """新增用户账号"""
        self._session.add(account)
        # 刷新以获取主键，但不提交事务
        await self._session.flush()
        return account
