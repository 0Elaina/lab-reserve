from datetime import datetime
from typing import Any, cast

from sqlalchemy import CursorResult, Select, delete, func, select, update
from sqlalchemy.ext.asyncio import AsyncSession

from lab_reserve.common.utils.sql_utils import contains_ilike
from lab_reserve.modules.lab.enums import LabStatus
from lab_reserve.modules.lab.models import Lab, LabCategory, LabOpenHour
from lab_reserve.modules.lab.schemas.lab_schemas import LabListQuery


class LabRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, lab_id: int) -> Lab | None:
        """根据主键 ID 查询实验室"""
        return await self._session.get(Lab, lab_id)

    async def get_by_name(self, name: str) -> Lab | None:
        """根据实验室名称精确查询"""
        return (
            await self._session.execute(select(Lab).where(Lab.name == name))
        ).scalar_one_or_none()

    async def get_with_category(
        self, lab_id: int, *, exclude_disabled: bool = False
    ) -> tuple[Lab, str] | None:
        """查询实验室及其所属分类名称"""
        stmt = (
            select(Lab, LabCategory.name)
            .join(LabCategory, Lab.category_id == LabCategory.id)
            .where(Lab.id == lab_id)
        )
        # 按需过滤已禁用状态的实验室
        if exclude_disabled:
            stmt = stmt.where(Lab.status != LabStatus.DISABLED)
        row = (await self._session.execute(stmt)).one_or_none()
        if row is None:
            return None
        return (row[0], str(row[1]))

    def build_list_query(
        self, query: LabListQuery, *, exclude_disabled: bool = False
    ) -> Select[Lab, str]:
        """构建实验室列表的条件查询语句"""
        stmt = select(Lab, LabCategory.name).join(LabCategory, Lab.category_id == LabCategory.id)
        # 动态拼接禁用过滤、分类、容量与状态筛选条件
        if exclude_disabled:
            stmt = stmt.where(Lab.status != LabStatus.DISABLED)
        if query.category_id is not None:
            stmt = stmt.where(Lab.category_id == query.category_id)
        if query.min_capacity is not None:
            stmt = stmt.where(Lab.capacity >= query.min_capacity)
        if query.status is not None:
            stmt = stmt.where(Lab.status == query.status)
        # 对名称、地点和描述执行忽略大小写的模糊匹配
        condition = contains_ilike(query.keyword, Lab.name, Lab.location, Lab.description)
        if condition is not None:
            stmt = stmt.where(condition)
        # 按创建时间和主键 ID 倒序排列
        return stmt.order_by(Lab.created_at.desc(), Lab.id.desc())

    async def list_open_hours(self, lab_id: int) -> list[LabOpenHour]:
        """获取指定实验室的开放时段列表"""

        # 按星期和开始时间升序排列
        result = await self._session.execute(
            select(LabOpenHour)
            .where(LabOpenHour.lab_id == lab_id)
            .order_by(LabOpenHour.day_of_week.asc(), LabOpenHour.open_time.asc())
        )
        return list(result.scalars().all())

    async def replace_open_hours(self, lab_id: int, open_hours: list[LabOpenHour]) -> None:
        """全量替换指定实验室的开放时段"""

        # 先删除原有开放时段再批量写入新数据
        await self._session.execute(delete(LabOpenHour).where(LabOpenHour.lab_id == lab_id))
        if open_hours:
            self._session.add_all(open_hours)
        # 刷新会话以立即同步变更到当前事务
        await self._session.flush()

    async def count_by_ids(self, lab_ids: list[int]) -> int:
        """统计指定 ID 列表中存在的实验室数量"""
        stmt = select(func.count(Lab.id)).where(Lab.id.in_(lab_ids))
        return int((await self._session.execute(stmt)).scalar_one())

    async def create(self, lab: Lab) -> Lab:
        """新增实验室记录"""

        self._session.add(lab)
        # 刷新会话以同步数据库生成的默认值和主键
        await self._session.flush()
        return lab

    async def update_status_by_ids(
        self, lab_ids: list[int], status: LabStatus, *, now: datetime
    ) -> int:
        """批量更新指定实验室的状态与更新时间"""
        stmt = update(Lab).where(Lab.id.in_(lab_ids)).values(status=status, updated_at=now)
        # 执行批量更新并返回实际受影响的行数
        result = cast(CursorResult[Any], await self._session.execute(stmt))
        return result.rowcount

    async def batch_delete_by_ids(self, lab_ids: list[int]) -> int:
        """根据 ID 列表批量删除实验室"""
        stmt = delete(Lab).where(Lab.id.in_(lab_ids))
        # 执行批量删除并返回实际删除的行数
        result = cast(CursorResult[Any], await self._session.execute(stmt))
        return result.rowcount
