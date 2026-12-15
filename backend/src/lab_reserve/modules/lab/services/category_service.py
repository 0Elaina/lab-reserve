from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from lab_reserve.common.exception import BusinessException
from lab_reserve.common.schemas import CreatedIdResponse
from lab_reserve.modules.lab.constants import LabApiCode
from lab_reserve.modules.lab.models import LabCategory
from lab_reserve.modules.lab.repositories.category_repository import LabCategoryRepository
from lab_reserve.modules.lab.schemas.category_schemas import (
    LabCategoryRequest,
    LabCategoryResponse,
    LabCategoryWithCountResponse,
)


class LabCategoryService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._lab_category_repo = LabCategoryRepository(session)

    async def _ensure_name_unique(self, name: str, *, exclude_id: int | None = None) -> None:
        """校验分类名称是否唯一"""
        category = await self._lab_category_repo.get_by_name(name)
        # 存在同名记录且非自身时抛出重复异常
        if category is not None and category.id != exclude_id:
            raise BusinessException(LabApiCode.CATEGORY_ALREADY_EXISTS)

    async def list_categories(self) -> list[LabCategoryResponse]:
        """获取全部实验室分类列表"""
        categories = await self._lab_category_repo.list_all()
        return [LabCategoryResponse.of(category) for category in categories]

    async def list_categories_with_count(self) -> list[LabCategoryWithCountResponse]:
        """获取全部实验室分类及其关联实验室数量"""
        rows = await self._lab_category_repo.list_all_with_lab_count()
        return [
            LabCategoryWithCountResponse.of(category, lab_count=count) for category, count in rows
        ]

    async def create_category(self, request: LabCategoryRequest) -> CreatedIdResponse:
        """创建新的实验室分类"""
        await self._ensure_name_unique(request.name)
        category = LabCategory(
            name=request.name, description=request.description, sort_order=request.sort_order
        )
        try:
            await self._lab_category_repo.create(category)
            await self._session.commit()

        except IntegrityError:
            # 捕获并发写入导致的唯一约束冲突并回滚事务
            await self._session.rollback()
            raise BusinessException(LabApiCode.CATEGORY_ALREADY_EXISTS) from None

        return CreatedIdResponse(id=str(category.id))

    async def update_category(self, category_id: int, request: LabCategoryRequest) -> None:
        """更新指定的实验室分类信息"""
        category = await self._lab_category_repo.get_by_id(category_id)
        if category is None:
            raise BusinessException(LabApiCode.CATEGORY_NOT_FOUND)

        # 仅在名称发生变更时重新校验唯一性
        if request.name != category.name:
            await self._ensure_name_unique(request.name, exclude_id=category_id)

        category.name = request.name
        category.description = request.description
        category.sort_order = request.sort_order

        try:
            await self._session.commit()
        except IntegrityError:
            # 捕获并发更新导致的唯一约束冲突并回滚事务
            await self._session.rollback()
            raise BusinessException(LabApiCode.CATEGORY_ALREADY_EXISTS) from None

    async def delete_category(self, category_id: int) -> None:
        """删除指定的实验室分类"""
        category = await self._lab_category_repo.get_by_id(category_id)
        if category is None:
            raise BusinessException(LabApiCode.CATEGORY_NOT_FOUND)

        # 存在关联实验室时禁止删除
        if await self._lab_category_repo.has_labs(category_id):
            raise BusinessException(LabApiCode.CATEGORY_IN_USE)

        try:
            await self._lab_category_repo.delete(category)
            await self._session.commit()
        except IntegrityError:
            # 捕获外键约束冲突并回滚事务
            await self._session.rollback()
            raise BusinessException(LabApiCode.CATEGORY_IN_USE) from None
