from datetime import datetime

from sqlalchemy.ext.asyncio import AsyncSession

from lab_reserve.common.enums import AccountType
from lab_reserve.common.exception import BusinessException
from lab_reserve.common.pagination import PageResult, paginate_query
from lab_reserve.common.schemas import BatchFailedItem, BatchPartialResponse
from lab_reserve.common.utils.time_utils import to_app_tz, utc_now
from lab_reserve.modules.lab.enums import LabStatus
from lab_reserve.modules.lab.models import Lab, LabOpenHour
from lab_reserve.modules.lab.repositories.lab_repository import LabRepository
from lab_reserve.modules.reservation.constants import ReservationApiCode
from lab_reserve.modules.reservation.enums import ReservationLogAction, ReservationStatus
from lab_reserve.modules.reservation.models import Reservation, ReservationLog
from lab_reserve.modules.reservation.repository import ReservationRepository
from lab_reserve.modules.reservation.schemas.action_schemas import ForceCancelReservationRequest
from lab_reserve.modules.reservation.schemas.reservation_schemas import (
    ReservationLogItem,
    ReservationManageDetailResponse,
    ReservationManageListItemResponse,
    ReservationManageListQuery,
)
from lab_reserve.modules.reservation.time_rules import (
    is_within_open_ranges,
    merge_open_hours_for_date,
)


class ReservationReviewService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._reservation_repo = ReservationRepository(session)
        self._lab_repo = LabRepository(session)

    async def list_reservations(
        self, query: ReservationManageListQuery
    ) -> PageResult[ReservationManageListItemResponse]:
        """多条件分页查询全局预约记录"""
        stmt = self._reservation_repo.build_manage_list_query(query)
        return await paginate_query(
            self._session,
            stmt,
            query,
            transformer=lambda rows: [
                ReservationManageListItemResponse.of_manage(reservation, lab=lab, user=user)
                for reservation, lab, user in rows
            ],
        )

    async def get_reservation(self, reservation_id: int) -> ReservationManageDetailResponse:
        """查询单条预约完整详情及状态变更流水"""
        row = await self._reservation_repo.get_with_lab_and_user(reservation_id)
        if row is None:
            raise BusinessException(ReservationApiCode.RESERVATION_NOT_FOUND)

        reservation, lab, user = row
        logs = await self._reservation_repo.list_logs_with_operator(reservation.id)
        log_items = [ReservationLogItem.of(log, operator_name=name) for log, name in logs]
        return ReservationManageDetailResponse.of_manage_detail(
            reservation, lab=lab, user=user, logs=log_items
        )

    @staticmethod
    def _validate_approve_candidate(
        reservation: Reservation,
        lab: Lab,
        *,
        now: datetime,
        open_hours: list[LabOpenHour],
        occupied_slots: list[tuple[int, datetime, datetime]],
    ) -> None:
        if reservation.status != ReservationStatus.PENDING:
            raise BusinessException(ReservationApiCode.RESERVATION_STATUS_INVALID)
        if now >= reservation.start_time:
            raise BusinessException(
                ReservationApiCode.RESERVATION_EXPIRED,
                "预约已过开始时间, 无法审核通过",
            )
        if lab.status != LabStatus.AVAILABLE:
            raise BusinessException(ReservationApiCode.LAB_UNAVAILABLE)
        if reservation.attendee_count > lab.capacity:
            raise BusinessException(ReservationApiCode.EXCEEDS_LAB_CAPACITY)

        local_start = to_app_tz(reservation.start_time)
        local_end = to_app_tz(reservation.end_time)
        open_ranges = merge_open_hours_for_date(local_start.date(), open_hours)
        if local_start.date() != local_end.date() or not is_within_open_ranges(
            local_start, local_end, open_ranges
        ):
            raise BusinessException(ReservationApiCode.OUTSIDE_OPEN_HOURS)

        if any(
            occ_id != reservation.id
            and occ_start < reservation.end_time
            and occ_end > reservation.start_time
            for occ_id, occ_start, occ_end in occupied_slots
        ):
            raise BusinessException(ReservationApiCode.RESERVATION_CONFLICT)

    async def _commit_batch_review(
        self,
        *,
        unique_ids: list[int],
        valid_ids: list[int],
        failed_map: dict[int, BatchFailedItem],
        target_status: ReservationStatus,
        action: ReservationLogAction,
        operator_id: int,
        operator_type: AccountType,
        remark: str | None,
        now: datetime,
        fail_fast: bool,
    ) -> BatchPartialResponse:
        """执行批量原子条件更新并批量写入状态变更流水"""
        updated_ids = await self._reservation_repo.batch_transition_status(
            valid_ids,
            expected_status=ReservationStatus.PENDING,
            target_status=target_status,
            now=now,
        )
        for rid in valid_ids:
            if rid not in updated_ids:
                if fail_fast:
                    await self._session.rollback()
                    raise BusinessException(ReservationApiCode.RESERVATION_STATUS_INVALID)
                code = ReservationApiCode.RESERVATION_STATUS_INVALID
                failed_map[rid] = BatchFailedItem(id=str(rid), code=code.code, message=code.message)

        logs = [
            ReservationLog(
                reservation_id=rid,
                action=action.value,
                from_status=ReservationStatus.PENDING.value,
                to_status=target_status.value,
                operator_id=operator_id,
                operator_type=operator_type.value,
                remark=remark,
            )
            for rid in valid_ids
            if rid in updated_ids
        ]
        if logs:
            await self._reservation_repo.add_logs(logs)
            await self._session.commit()
        else:
            await self._session.rollback()

        failed_items = [failed_map[rid] for rid in unique_ids if rid in failed_map]
        return BatchPartialResponse(succeeded_count=len(logs), failed_items=failed_items)

    async def approve_by_ids(
        self,
        operator_id: int,
        operator_type: AccountType,
        reservation_ids: list[int],
        remark: str | None,
        *,
        fail_fast: bool = False,
    ) -> BatchPartialResponse:
        """批量审核通过预约 (单条操作复用单元素列表并开启 fail_fast)"""
        unique_ids = list(dict.fromkeys(reservation_ids))
        records_map = await self._reservation_repo.get_by_ids_with_lab(unique_ids)

        locked_lab_ids = sorted({lab.id for _, lab in records_map.values()})
        if locked_lab_ids:
            # 结束探测读事务后再获取写锁并刷新实体, 兼顾 SQLite 写锁排队与最新状态读取
            await self._session.rollback()
            await self._reservation_repo.acquire_lab_locks(locked_lab_ids)
            records_map = await self._reservation_repo.get_by_ids_with_lab(
                unique_ids, populate_existing=True
            )

        now = utc_now()
        pending_pairs = [
            pair for pair in records_map.values() if pair[0].status == ReservationStatus.PENDING
        ]
        open_hours_by_lab: dict[int, list[LabOpenHour]] = {}
        occupied_by_lab: dict[int, list[tuple[int, datetime, datetime]]] = {}
        if pending_pairs:
            target_lab_ids = sorted({lab.id for _, lab in pending_pairs})
            open_hours_by_lab = await self._lab_repo.list_open_hours_by_lab_ids(target_lab_ids)
            min_start = min(res.start_time for res, _ in pending_pairs)
            max_end = max(res.end_time for res, _ in pending_pairs)
            occupied_by_lab = await self._reservation_repo.list_occupied_for_labs(
                target_lab_ids, min_start, max_end, now=now
            )

        valid_ids: list[int] = []
        failed_map: dict[int, BatchFailedItem] = {}

        for rid in unique_ids:
            pair = records_map.get(rid)
            try:
                if pair is None:
                    raise BusinessException(ReservationApiCode.RESERVATION_NOT_FOUND)
                reservation, lab = pair
                lab_occupied = occupied_by_lab.setdefault(lab.id, [])
                self._validate_approve_candidate(
                    reservation,
                    lab,
                    now=now,
                    open_hours=open_hours_by_lab.get(lab.id, []),
                    occupied_slots=lab_occupied,
                )
                valid_ids.append(rid)
                # 同批后续候选立即感知已通过占位
                lab_occupied.append((reservation.id, reservation.start_time, reservation.end_time))
            except BusinessException as exc:
                if fail_fast:
                    await self._session.rollback()
                    raise
                failed_map[rid] = BatchFailedItem(
                    id=str(rid), code=exc.api_code.code, message=exc.message
                )

        return await self._commit_batch_review(
            unique_ids=unique_ids,
            valid_ids=valid_ids,
            failed_map=failed_map,
            target_status=ReservationStatus.APPROVED,
            action=ReservationLogAction.APPROVE,
            operator_id=operator_id,
            operator_type=operator_type,
            remark=remark,
            now=now,
            fail_fast=fail_fast,
        )

    async def reject_by_ids(
        self,
        operator_id: int,
        operator_type: AccountType,
        reservation_ids: list[int],
        remark: str,
        *,
        fail_fast: bool = False,
    ) -> BatchPartialResponse:
        """批量审核驳回预约 (单条操作复用单元素列表并开启 fail_fast)"""
        unique_ids = list(dict.fromkeys(reservation_ids))
        records_map = await self._reservation_repo.get_by_ids(unique_ids)

        valid_ids: list[int] = []
        failed_map: dict[int, BatchFailedItem] = {}

        for rid in unique_ids:
            reservation = records_map.get(rid)
            try:
                if reservation is None:
                    raise BusinessException(ReservationApiCode.RESERVATION_NOT_FOUND)
                if reservation.status != ReservationStatus.PENDING:
                    raise BusinessException(ReservationApiCode.RESERVATION_STATUS_INVALID)
                valid_ids.append(rid)
            except BusinessException as exc:
                if fail_fast:
                    await self._session.rollback()
                    raise
                failed_map[rid] = BatchFailedItem(
                    id=str(rid), code=exc.api_code.code, message=exc.message
                )

        return await self._commit_batch_review(
            unique_ids=unique_ids,
            valid_ids=valid_ids,
            failed_map=failed_map,
            target_status=ReservationStatus.REJECTED,
            action=ReservationLogAction.REJECT,
            operator_id=operator_id,
            operator_type=operator_type,
            remark=remark,
            now=utc_now(),
            fail_fast=fail_fast,
        )

    async def force_cancel_reservation(
        self,
        operator_id: int,
        operator_type: AccountType,
        reservation_id: int,
        request: ForceCancelReservationRequest,
    ) -> None:
        """干预取消未结束的待审核或已通过预约"""
        reservation = await self._reservation_repo.get_by_id(reservation_id)
        if reservation is None:
            raise BusinessException(ReservationApiCode.RESERVATION_NOT_FOUND)

        old_status = reservation.status
        if old_status not in (ReservationStatus.PENDING, ReservationStatus.APPROVED):
            raise BusinessException(ReservationApiCode.RESERVATION_STATUS_INVALID)

        now = utc_now()
        if now >= reservation.end_time:
            raise BusinessException(
                ReservationApiCode.RESERVATION_EXPIRED,
                "预约已结束, 无法取消",
            )

        updated = await self._reservation_repo.transition_status(
            reservation.id,
            expected_status=ReservationStatus(old_status),
            target_status=ReservationStatus.CANCELLED,
            now=now,
        )
        if not updated:
            await self._session.rollback()
            raise BusinessException(ReservationApiCode.RESERVATION_STATUS_INVALID)

        await self._reservation_repo.add_log(
            ReservationLog(
                reservation_id=reservation.id,
                action=ReservationLogAction.FORCE_CANCEL.value,
                from_status=old_status,
                to_status=ReservationStatus.CANCELLED.value,
                operator_id=operator_id,
                operator_type=operator_type.value,
                remark=request.reason,
            )
        )
        await self._session.commit()
