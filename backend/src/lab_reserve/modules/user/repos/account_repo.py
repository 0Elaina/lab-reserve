from collections.abc import Sequence
from datetime import datetime

from sqlalchemy import Select, exists, or_, select, update
from sqlalchemy.engine import CursorResult
from sqlalchemy.ext.asyncio import AsyncSession

from lab_reserve.common.auth.enums import AccountType
from lab_reserve.common.utils.sql_utils import ilike_contains
from lab_reserve.common.web.pagination import PageQuery, PageResult, paginate
from lab_reserve.modules.user.enums import AccountStatus
from lab_reserve.modules.user.models import UserAccount


class AccountRepo:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, account_id: int) -> UserAccount | None:
        return await self._session.get(UserAccount, account_id)

    async def list_by_ids(self, account_ids: Sequence[int]) -> list[UserAccount]:
        # 单条集合查询拉取目标账号列表 供状态更新前清洗筛选
        stmt = select(UserAccount).where(UserAccount.id.in_(account_ids))
        result = await self._session.scalars(stmt)
        return list(result.all())

    async def get_by_username(self, username: str) -> UserAccount | None:
        stmt = select(UserAccount).where(UserAccount.username == username)
        return await self._session.scalar(stmt)

    async def exists_admin(self) -> bool:
        # 检查是否已存在管理端账号 供启动时幂等初始化判断
        stmt = select(
            exists().where(UserAccount.account_type == AccountType.ADMIN.value)
        )
        return bool(await self._session.scalar(stmt))

    async def create(self, account: UserAccount) -> UserAccount:
        self._session.add(account)
        await self._session.flush()
        return account

    async def list_paginated(
        self,
        page_query: PageQuery,
        *,
        keyword: str | None = None,
        account_type: AccountType | None = None,
        status: AccountStatus | None = None,
    ) -> PageResult[UserAccount]:
        # 按关键词、账号类型与状态条件分页查询账号列表
        stmt: Select[UserAccount] = select(UserAccount).order_by(UserAccount.id.desc())
        if keyword:
            stmt = stmt.where(
                or_(
                    ilike_contains(UserAccount.username, keyword),
                    ilike_contains(UserAccount.nickname, keyword),
                )
            )
        if account_type is not None:
            stmt = stmt.where(UserAccount.account_type == account_type.value)
        if status is not None:
            stmt = stmt.where(UserAccount.status == status.value)
        return await paginate(self._session, stmt, page_query)

    async def update_status_by_ids(
        self,
        account_ids: Sequence[int],
        status: AccountStatus,
        updated_at: datetime,
    ) -> int:
        # 通过单条集合 UPDATE 更新目标账号状态 统一承接单条与批量场景
        stmt = (
            update(UserAccount)
            .where(UserAccount.id.in_(account_ids))
            .values(status=status.value, updated_at=updated_at)
        )
        result: CursorResult[tuple[()]] = await self._session.execute(stmt)
        return int(result.rowcount or 0)
