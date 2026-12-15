from datetime import datetime

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from lab_reserve.common.enums import AccountType
from lab_reserve.modules.lab.enums import LabStatus
from lab_reserve.modules.lab.models import Lab, LabCategory
from lab_reserve.modules.reservation.enums import ReservationStatus
from lab_reserve.modules.reservation.models import Reservation
from lab_reserve.modules.user.models import UserAccount


class AnalyticsRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    async def count_labs_by_status(self) -> dict[str, int]:
        """按状态汇总实验室数量"""
        stmt = select(Lab.status, func.count(Lab.id)).group_by(Lab.status)
        rows = (await self._session.execute(stmt)).all()
        return {str(status): int(count) for status, count in rows}

    async def count_regular_users(self) -> int:
        """统计普通用户账号总数"""
        stmt = select(func.count(UserAccount.id)).where(
            UserAccount.account_type == AccountType.USER
        )
        return int((await self._session.execute(stmt)).scalar_one())

    async def count_pending_reservations(self) -> int:
        """统计全局当前待审核预约总数"""
        stmt = select(func.count(Reservation.id)).where(
            Reservation.status == ReservationStatus.PENDING
        )
        return int((await self._session.execute(stmt)).scalar_one())

    async def list_active_labs(self) -> list[tuple[int, datetime]]:
        """查询全部非停用实验室 ID 与创建时间"""
        stmt = (
            select(Lab.id, Lab.created_at)
            .where(Lab.status != LabStatus.DISABLED)
            .order_by(Lab.id.asc())
        )
        rows = (await self._session.execute(stmt)).all()
        return [(int(lab_id), created_at) for lab_id, created_at in rows]

    async def list_labs_with_category(self) -> list[tuple[int, str, int, str, str, datetime]]:
        """查询全部实验室及所属分类基础信息与创建时间"""
        stmt = (
            select(
                Lab.id,
                Lab.name,
                Lab.category_id,
                LabCategory.name,
                Lab.status,
                Lab.created_at,
            )
            .join(LabCategory, Lab.category_id == LabCategory.id)
            .order_by(Lab.id.asc())
        )
        rows = (await self._session.execute(stmt)).all()
        return [
            (
                int(lab_id),
                str(lab_name),
                int(category_id),
                str(category_name),
                str(status),
                created_at,
            )
            for lab_id, lab_name, category_id, category_name, status, created_at in rows
        ]

    async def list_categories_with_lab_count(self) -> list[tuple[int, str, int]]:
        """查询全部分类及其下属实验室数量"""
        stmt = (
            select(LabCategory.id, LabCategory.name, func.count(Lab.id))
            .outerjoin(Lab, Lab.category_id == LabCategory.id)
            .group_by(LabCategory.id)
            .order_by(LabCategory.sort_order.asc(), LabCategory.id.asc())
        )
        rows = (await self._session.execute(stmt)).all()
        return [(int(cat_id), str(name), int(lab_count)) for cat_id, name, lab_count in rows]

    async def list_reservation_metrics(
        self, range_start: datetime, range_end: datetime
    ) -> list[tuple[int, str, datetime, datetime]]:
        """查询时间窗内预约的窄列指标投影 (lab_id, status, start_time, end_time)"""
        stmt = select(
            Reservation.lab_id,
            Reservation.status,
            Reservation.start_time,
            Reservation.end_time,
        ).where(
            Reservation.start_time >= range_start,
            Reservation.start_time < range_end,
        )
        rows = (await self._session.execute(stmt)).all()
        return [
            (int(lab_id), str(status), start_time, end_time)
            for lab_id, status, start_time, end_time in rows
        ]
