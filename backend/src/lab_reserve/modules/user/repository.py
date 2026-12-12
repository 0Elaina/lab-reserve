from sqlalchemy import Select, select
from sqlalchemy.ext.asyncio import AsyncSession

from lab_reserve.common.enums import AccountType
from lab_reserve.common.utils.sql_utils import contains_ilike
from lab_reserve.modules.user.enums import AccountStatus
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

    async def get_by_id_and_type(
        self, account_id: int, account_type: AccountType
    ) -> UserAccount | None:
        """根据 ID 和账号类型查询用户账号"""

        stmt = select(UserAccount).where(
            UserAccount.id == account_id, UserAccount.account_type == account_type
        )
        return (await self._session.execute(stmt)).scalar_one_or_none()

    def build_list_query(
        self,
        *,
        account_type: AccountType,
        keyword: str | None = None,
        status: AccountStatus | None = None,
    ) -> Select[tuple[UserAccount]]:
        """构建用户账号列表查询语句"""

        # 按账号类型筛选
        stmt = select(UserAccount).where(UserAccount.account_type == account_type)
        # 按账号状态筛选
        if status is not None:
            stmt = stmt.where(UserAccount.status == status)

        # 按关键词模糊匹配多个字段
        condition = contains_ilike(
            keyword,
            UserAccount.username,
            UserAccount.nickname,
            UserAccount.email,
            UserAccount.phone,
        )
        if condition is not None:
            stmt = stmt.where(condition)
        # 按创建时间和主键倒序排列
        stmt = stmt.order_by(UserAccount.created_at.desc(), UserAccount.id.desc())
        return stmt
