from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from lab_reserve.common.exception import BusinessException
from lab_reserve.common.pagination import PageResult, paginate_query
from lab_reserve.common.schemas import BatchAffectedResponse, CreatedIdResponse
from lab_reserve.common.utils.time_utils import utc_now
from lab_reserve.core.storage.service import storage_service
from lab_reserve.core.storage.types import FileCategory
from lab_reserve.modules.lab.constants import LabApiCode
from lab_reserve.modules.lab.enums import LabStatus
from lab_reserve.modules.lab.models import Lab, LabOpenHour
from lab_reserve.modules.lab.repositories.category_repository import LabCategoryRepository
from lab_reserve.modules.lab.repositories.lab_repository import LabRepository
from lab_reserve.modules.lab.schemas.lab_schemas import (
    LabListItemResponse,
    LabListQuery,
    LabManageDetailResponse,
    LabOpenHourItem,
    LabUpsertRequest,
    ReplaceLabOpenHoursRequest,
)


class LabService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._lab_repo = LabRepository(session)
        self._lab_category_repo = LabCategoryRepository(session)

    async def list_labs(
        self, query: LabListQuery, *, exclude_disabled: bool = False
    ) -> PageResult[LabListItemResponse]:
        """分页查询实验室列表"""
        stmt = self._lab_repo.build_list_query(query, exclude_disabled=exclude_disabled)
        return await paginate_query(
            self._session,
            stmt,
            query,
            transformer=lambda rows: [
                LabListItemResponse.of(
                    lab,
                    category_name=category_name,
                    cover_url=storage_service.build_url(lab.cover_key),
                )
                for lab, category_name in rows
            ],
        )

    async def get_lab(
        self, lab_id: int, *, exclude_disabled: bool = False
    ) -> LabManageDetailResponse:
        """查询实验室详情及开放时间 (C 端由响应模型自动裁剪 cover_key)"""
        row = await self._lab_repo.get_with_category(lab_id, exclude_disabled=exclude_disabled)
        if row is None:
            raise BusinessException(LabApiCode.LAB_NOT_FOUND)

        lab, category_name = row
        open_hours = await self._lab_repo.list_open_hours(lab.id)
        open_hour_items = [LabOpenHourItem.of(item) for item in open_hours]
        cover_url = storage_service.build_url(lab.cover_key)

        return LabManageDetailResponse.of(
            lab,
            category_name=category_name,
            cover_url=cover_url,
            open_hours=open_hour_items,
        )

    async def create_lab(self, request: LabUpsertRequest) -> CreatedIdResponse:
        """创建实验室"""
        # 校验所属分类与封面图存在性
        if await self._lab_category_repo.get_by_id(request.category_id) is None:
            raise BusinessException(LabApiCode.CATEGORY_NOT_FOUND)
        if request.cover_key is not None and not await storage_service.exists(
            request.cover_key, directory=FileCategory.IMAGE
        ):
            raise BusinessException(LabApiCode.INVALID_COVER)

        lab = Lab(
            category_id=request.category_id,
            name=request.name,
            location=request.location,
            capacity=request.capacity,
            description=request.description,
            cover_key=request.cover_key,
        )
        try:
            await self._lab_repo.create(lab)
            await self._session.commit()
        except IntegrityError:
            # 捕获名称唯一约束冲突并回滚事务
            await self._session.rollback()
            raise BusinessException(LabApiCode.LAB_ALREADY_EXISTS) from None

        return CreatedIdResponse(id=str(lab.id))

    async def update_lab(self, lab_id: int, request: LabUpsertRequest) -> None:
        """全量更新实验室基础信息"""
        lab = await self._lab_repo.get_by_id(lab_id)
        if lab is None:
            raise BusinessException(LabApiCode.LAB_NOT_FOUND)

        # 校验所属分类与封面图存在性
        if await self._lab_category_repo.get_by_id(request.category_id) is None:
            raise BusinessException(LabApiCode.CATEGORY_NOT_FOUND)
        if request.cover_key is not None and not await storage_service.exists(
            request.cover_key, directory=FileCategory.IMAGE
        ):
            raise BusinessException(LabApiCode.INVALID_COVER)

        lab.category_id = request.category_id
        lab.name = request.name
        lab.location = request.location
        lab.capacity = request.capacity
        lab.description = request.description
        lab.cover_key = request.cover_key

        try:
            await self._session.commit()
        except IntegrityError:
            # 捕获名称唯一约束冲突并回滚事务
            await self._session.rollback()
            raise BusinessException(LabApiCode.LAB_ALREADY_EXISTS) from None

    async def update_status_by_ids(
        self, lab_ids: list[int], status: LabStatus
    ) -> BatchAffectedResponse:
        """批量修改实验室状态 (单条操作复用单元素列表, 全量原子生效)"""
        unique_ids = list(dict.fromkeys(lab_ids))
        affected = await self._lab_repo.update_status_by_ids(unique_ids, status, now=utc_now())
        # 存在无效实验室 ID 时整批回滚
        if affected != len(unique_ids):
            await self._session.rollback()
            raise BusinessException(LabApiCode.LAB_NOT_FOUND)

        await self._session.commit()
        return BatchAffectedResponse(affected_count=affected)

    async def delete_by_ids(self, lab_ids: list[int]) -> BatchAffectedResponse:
        """批量删除实验室 (单条操作复用单元素列表, 全量原子生效)"""
        unique_ids = list(dict.fromkeys(lab_ids))
        try:
            affected = await self._lab_repo.batch_delete_by_ids(unique_ids)
            # 存在无效实验室 ID 时整批回滚
            if affected != len(unique_ids):
                await self._session.rollback()
                raise BusinessException(LabApiCode.LAB_NOT_FOUND)
            await self._session.commit()
        except IntegrityError:
            # 存在关联预约等外键引用时整批回滚
            await self._session.rollback()
            raise BusinessException(LabApiCode.LAB_IN_USE) from None

        return BatchAffectedResponse(affected_count=affected)

    async def replace_open_hours(
        self, lab_id: int, request: ReplaceLabOpenHoursRequest
    ) -> None:
        """全量替换指定实验室的周开放时间规则"""
        lab = await self._lab_repo.get_by_id(lab_id)
        if lab is None:
            raise BusinessException(LabApiCode.LAB_NOT_FOUND)

        # 按星期与开始时间排序并校验同日时段不重叠 (允许首尾相接)
        sorted_items = sorted(request.items, key=lambda item: (item.day_of_week, item.open_time))
        for prev, curr in zip(sorted_items, sorted_items[1:], strict=False):
            if prev.day_of_week == curr.day_of_week and prev.close_time > curr.open_time:
                raise BusinessException(LabApiCode.INVALID_OPEN_HOURS)

        open_hours = [
            LabOpenHour(
                lab_id=lab.id,
                day_of_week=item.day_of_week,
                open_time=item.open_time,
                close_time=item.close_time,
            )
            for item in sorted_items
        ]
        await self._lab_repo.replace_open_hours(lab.id, open_hours)
        await self._session.commit()
