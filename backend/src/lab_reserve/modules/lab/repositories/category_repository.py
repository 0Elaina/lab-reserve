from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from lab_reserve.modules.lab.models import Lab, LabCategory


class LabCategoryRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def get_by_id(self, category_id: int) -> LabCategory | None:
        """根据主键 ID 查询实验室分类"""
        return await self._session.get(LabCategory, category_id)

    async def get_by_name(self, name: str) -> LabCategory | None:
        """根据分类名称精确查询实验室分类"""
        category = (
            await self._session.execute(select(LabCategory).where(LabCategory.name == name))
        ).scalar_one_or_none()
        return category

    async def list_all(self) -> list[LabCategory]:
        """获取全部实验室分类列表"""

        # 按排序权重和主键 ID 升序排列
        categories = (
            (
                await self._session.execute(
                    select(LabCategory).order_by(LabCategory.sort_order.asc(), LabCategory.id.asc())
                )
            )
            .scalars()
            .all()
        )
        return list(categories)

    async def list_all_with_lab_count(self) -> list[tuple[LabCategory, int]]:
        """获取全部实验室分类及其关联的实验室数量"""

        # 左连接实验室表并按分类分组统计数量
        stmt = (
            select(LabCategory, func.count(Lab.id))
            .outerjoin(Lab, Lab.category_id == LabCategory.id)
            .group_by(LabCategory.id)
            .order_by(LabCategory.sort_order.asc(), LabCategory.id.asc())
        )
        result = await self._session.execute(stmt)
        return [(row[0], int(row[1])) for row in result.all()]

    async def has_labs(self, category_id: int) -> bool:
        """检查指定分类下是否存在关联实验室"""

        # 仅查询单条主键记录以优化存在性判断
        result = await self._session.execute(
            select(Lab.id).where(Lab.category_id == category_id).limit(1)
        )
        return result.scalar_one_or_none() is not None

    async def create(self, category: LabCategory) -> LabCategory:
        """新增实验室分类记录"""

        self._session.add(category)
        # 刷新会话以同步数据库生成的默认值和主键
        await self._session.flush()
        return category

    async def delete(self, category: LabCategory) -> None:
        """删除指定的实验室分类记录"""

        await self._session.delete(category)
        # 刷新会话以立即提交删除变更到事务
        await self._session.flush()
