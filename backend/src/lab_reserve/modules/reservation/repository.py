from datetime import datetime
from typing import Any, cast

from sqlalchemy import ColumnElement, Select, and_, func, insert, or_, select, update
from sqlalchemy.engine import CursorResult
from sqlalchemy.ext.asyncio import AsyncSession

from lab_reserve.common.utils.sql_utils import contains_ilike
from lab_reserve.common.utils.time_utils import utc_now
from lab_reserve.modules.lab.models import Lab
from lab_reserve.modules.reservation.enums import ReservationStatus
from lab_reserve.modules.reservation.models import Reservation, ReservationLog
from lab_reserve.modules.reservation.schemas.reservation_schemas import (
    ReservationListQuery,
    ReservationManageListQuery,
)
from lab_reserve.modules.user.models import UserAccount


class ReservationRepository:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session

    @staticmethod
    def _occupying_condition(now: datetime) -> ColumnElement[bool]:
        """有效占位条件: 已通过预约, 或尚未过开始时间的待审核预约"""
        return or_(
            Reservation.status == ReservationStatus.APPROVED,
            and_(
                Reservation.status == ReservationStatus.PENDING,
                Reservation.start_time > now,
            ),
        )

    async def acquire_lab_locks(self, lab_ids: list[int]) -> None:
        """按实验室 ID 升序批量加写锁, 串行化冲突校验与写入 (兼容 SQLite 与 PostgreSQL)"""
        unique_ids = sorted(set(lab_ids))
        if not unique_ids:
            return
        dialect_name = self._session.get_bind().dialect.name
        if dialect_name == "sqlite":
            # 无副作用更新 labs 主键列以在 SQLite 中获取 RESERVED 写锁, 保持 updated_at 不变
            await self._session.execute(
                update(Lab)
                .where(Lab.id.in_(unique_ids))
                .values(id=Lab.id, updated_at=Lab.updated_at)
            )
            return

        await self._session.execute(
            select(Lab.id).where(Lab.id.in_(unique_ids)).order_by(Lab.id.asc()).with_for_update()
        )

    async def acquire_lab_lock(self, lab_id: int) -> None:
        """对单个实验室加写锁 (复用批量实现)"""
        await self.acquire_lab_locks([lab_id])

    async def has_time_conflict(
        self,
        lab_id: int,
        start_time: datetime,
        end_time: datetime,
        *,
        now: datetime,
        exclude_id: int | None = None,
    ) -> bool:
        """检查指定实验室在 [start_time, end_time) 内是否存在有效占位冲突"""
        stmt = select(Reservation.id).where(
            Reservation.lab_id == lab_id,
            self._occupying_condition(now),
            Reservation.start_time < end_time,
            Reservation.end_time > start_time,
        )
        if exclude_id is not None:
            stmt = stmt.where(Reservation.id != exclude_id)
        return (await self._session.execute(stmt.limit(1))).scalar_one_or_none() is not None

    async def count_applicant_active(self, applicant_id: int, *, now: datetime) -> int:
        """统计申请人当前未结束的有效占位预约数量"""
        stmt = select(func.count(Reservation.id)).where(
            Reservation.user_id == applicant_id,
            Reservation.end_time > now,
            self._occupying_condition(now),
        )
        return int((await self._session.execute(stmt)).scalar_one())

    async def list_occupied_for_range(
        self,
        lab_id: int,
        range_start: datetime,
        range_end: datetime,
        *,
        now: datetime,
    ) -> list[Reservation]:
        """查询实验室在指定时间范围内的有效占位预约, 按开始时间升序返回"""
        stmt = (
            select(Reservation)
            .where(
                Reservation.lab_id == lab_id,
                self._occupying_condition(now),
                Reservation.start_time < range_end,
                Reservation.end_time > range_start,
            )
            .order_by(Reservation.start_time.asc(), Reservation.id.asc())
        )
        return list((await self._session.execute(stmt)).scalars().all())

    async def create(self, reservation: Reservation, log: ReservationLog) -> Reservation:
        """写入预约记录与初始提交流水"""
        self._session.add(reservation)
        await self._session.flush()
        log.reservation_id = reservation.id
        self._session.add(log)
        await self._session.flush()
        return reservation

    async def add_log(self, log: ReservationLog) -> None:
        """追加状态变更流水"""
        self._session.add(log)
        await self._session.flush()

    async def add_logs(self, logs: list[ReservationLog]) -> None:
        """批量写入状态变更流水 (使用 Core 批量插入避免逐条 INSERT)"""
        if not logs:
            return
        now = utc_now()
        rows = [
            {
                "reservation_id": log.reservation_id,
                "action": log.action,
                "from_status": log.from_status,
                "to_status": log.to_status,
                "operator_id": log.operator_id,
                "operator_type": log.operator_type,
                "remark": log.remark,
                "created_at": log.created_at or now,
            }
            for log in logs
        ]
        await self._session.execute(insert(ReservationLog), rows)

    async def transition_status(
        self,
        reservation_id: int,
        *,
        expected_status: ReservationStatus,
        target_status: ReservationStatus,
        now: datetime,
    ) -> bool:
        """原子条件更新单条预约状态, 防止并发覆盖"""
        stmt = (
            update(Reservation)
            .where(
                Reservation.id == reservation_id,
                Reservation.status == expected_status,
            )
            .values(status=target_status.value, updated_at=now)
        )
        result = cast(CursorResult[Any], await self._session.execute(stmt))
        return result.rowcount == 1

    async def batch_transition_status(
        self,
        reservation_ids: list[int],
        *,
        expected_status: ReservationStatus,
        target_status: ReservationStatus,
        now: datetime,
    ) -> set[int]:
        """批量原子条件更新预约状态, 返回实际完成状态迁移的预约 ID 集合"""
        if not reservation_ids:
            return set()
        stmt = (
            update(Reservation)
            .where(
                Reservation.id.in_(reservation_ids),
                Reservation.status == expected_status,
            )
            .values(status=target_status.value, updated_at=now)
            .returning(Reservation.id)
        )
        return set((await self._session.execute(stmt)).scalars().all())

    async def get_by_id(self, reservation_id: int) -> Reservation | None:
        """根据主键 ID 查询预约记录"""
        return await self._session.get(Reservation, reservation_id)

    async def get_with_lab(
        self, reservation_id: int, *, user_id: int | None = None
    ) -> tuple[Reservation, Lab] | None:
        """查询预约及关联实验室 (可限定归属用户)"""
        stmt = (
            select(Reservation, Lab)
            .join(Lab, Reservation.lab_id == Lab.id)
            .where(Reservation.id == reservation_id)
        )
        if user_id is not None:
            stmt = stmt.where(Reservation.user_id == user_id)
        row = (await self._session.execute(stmt)).one_or_none()
        if row is None:
            return None
        return (row[0], row[1])

    async def get_with_lab_and_user(
        self, reservation_id: int
    ) -> tuple[Reservation, Lab, UserAccount] | None:
        """查询预约及关联实验室、预约用户"""
        stmt = (
            select(Reservation, Lab, UserAccount)
            .join(Lab, Reservation.lab_id == Lab.id)
            .join(UserAccount, Reservation.user_id == UserAccount.id)
            .where(Reservation.id == reservation_id)
        )
        row = (await self._session.execute(stmt)).one_or_none()
        if row is None:
            return None
        return (row[0], row[1], row[2])

    async def list_occupied_for_labs(
        self,
        lab_ids: list[int],
        range_start: datetime,
        range_end: datetime,
        *,
        now: datetime,
    ) -> dict[int, list[tuple[int, datetime, datetime]]]:
        """批量查询多个实验室在指定时间范围内的有效占位区间"""
        unique_ids = list(dict.fromkeys(lab_ids))
        if not unique_ids:
            return {}
        stmt = (
            select(Reservation.lab_id, Reservation.id, Reservation.start_time, Reservation.end_time)
            .where(
                Reservation.lab_id.in_(unique_ids),
                self._occupying_condition(now),
                Reservation.start_time < range_end,
                Reservation.end_time > range_start,
            )
            .order_by(Reservation.lab_id.asc(), Reservation.start_time.asc(), Reservation.id.asc())
        )
        grouped: dict[int, list[tuple[int, datetime, datetime]]] = {
            lab_id: [] for lab_id in unique_ids
        }
        for lab_id, reservation_id, start_time, end_time in (
            await self._session.execute(stmt)
        ).all():
            grouped[int(lab_id)].append((int(reservation_id), start_time, end_time))
        return grouped

    async def get_by_ids(self, reservation_ids: list[int]) -> dict[int, Reservation]:
        """批量加载预约记录, 返回 {reservation_id: reservation}"""
        if not reservation_ids:
            return {}
        stmt = select(Reservation).where(Reservation.id.in_(reservation_ids))
        rows = (await self._session.execute(stmt)).scalars().all()
        return {item.id: item for item in rows}

    async def get_by_ids_with_lab(
        self, reservation_ids: list[int], *, populate_existing: bool = False
    ) -> dict[int, tuple[Reservation, Lab]]:
        """批量加载预约及关联实验室, 返回 {reservation_id: (reservation, lab)}"""
        if not reservation_ids:
            return {}
        stmt = (
            select(Reservation, Lab)
            .join(Lab, Reservation.lab_id == Lab.id)
            .where(Reservation.id.in_(reservation_ids))
        )
        if populate_existing:
            stmt = stmt.execution_options(populate_existing=True)
        rows = (await self._session.execute(stmt)).all()
        return {row[0].id: (row[0], row[1]) for row in rows}

    async def list_logs_with_operator(
        self, reservation_id: int
    ) -> list[tuple[ReservationLog, str]]:
        """按时间正序查询预约的状态变更流水及操作人昵称"""
        stmt = (
            select(ReservationLog, UserAccount.nickname)
            .join(UserAccount, ReservationLog.operator_id == UserAccount.id)
            .where(ReservationLog.reservation_id == reservation_id)
            .order_by(ReservationLog.created_at.asc(), ReservationLog.id.asc())
        )
        rows = (await self._session.execute(stmt)).all()
        return [(row[0], str(row[1])) for row in rows]

    @staticmethod
    def _apply_common_filters(stmt: Select[Any], query: ReservationListQuery) -> Select[Any]:
        if query.status is not None:
            stmt = stmt.where(Reservation.status == query.status)
        if query.lab_id is not None:
            stmt = stmt.where(Reservation.lab_id == query.lab_id)
        if query.start_from is not None:
            stmt = stmt.where(Reservation.end_time > query.start_from)
        if query.end_to is not None:
            stmt = stmt.where(Reservation.start_time < query.end_to)
        return stmt

    def build_applicant_list_query(
        self, applicant_id: int, query: ReservationListQuery
    ) -> Select[tuple[Reservation, Lab]]:
        """构建按申请人维度的预约列表查询语句"""
        stmt = (
            select(Reservation, Lab)
            .join(Lab, Reservation.lab_id == Lab.id)
            .where(Reservation.user_id == applicant_id)
        )
        stmt = self._apply_common_filters(stmt, query)
        return stmt.order_by(Reservation.created_at.desc(), Reservation.id.desc())

    def build_manage_list_query(
        self, query: ReservationManageListQuery
    ) -> Select[tuple[Reservation, Lab, UserAccount]]:
        """构建全局管理维度的预约列表查询语句"""
        stmt = (
            select(Reservation, Lab, UserAccount)
            .join(Lab, Reservation.lab_id == Lab.id)
            .join(UserAccount, Reservation.user_id == UserAccount.id)
        )
        stmt = self._apply_common_filters(stmt, query)
        if query.user_id is not None:
            stmt = stmt.where(Reservation.user_id == query.user_id)
        condition = contains_ilike(
            query.keyword,
            Lab.name,
            UserAccount.username,
            UserAccount.nickname,
            Reservation.purpose,
        )
        if condition is not None:
            stmt = stmt.where(condition)
        return stmt.order_by(Reservation.created_at.desc(), Reservation.id.desc())
