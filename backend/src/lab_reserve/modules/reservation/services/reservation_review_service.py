from sqlalchemy.ext.asyncio import AsyncSession

from lab_reserve.common.enums import AccountType
from lab_reserve.common.exception import BusinessException
from lab_reserve.common.pagination import PageResult, paginate_query
from lab_reserve.common.schemas import BatchFailedItem, BatchPartialResponse
from lab_reserve.common.utils.time_utils import utc_now
from lab_reserve.modules.lab.enums import LabStatus
from lab_reserve.modules.lab.models import Lab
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


class ReservationReviewService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._reservation_repo = ReservationRepository(session)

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

    async def _approve_one(
        self,
        operator_id: int,
        operator_type: AccountType,
        reservation: Reservation,
        lab: Lab,
        remark: str | None,
    ) -> None:
        now = utc_now()
        if reservation.status != ReservationStatus.PENDING:
            raise BusinessException(ReservationApiCode.RESERVATION_STATUS_INVALID)
        if now >= reservation.start_time:
            raise BusinessException(
                ReservationApiCode.RESERVATION_EXPIRED,
                "预约已过开始时间, 无法审核通过",
            )
        if lab.status != LabStatus.AVAILABLE:
            raise BusinessException(ReservationApiCode.LAB_UNAVAILABLE)

        if await self._reservation_repo.has_time_conflict(
            lab.id,
            reservation.start_time,
            reservation.end_time,
            now=now,
            exclude_id=reservation.id,
        ):
            raise BusinessException(ReservationApiCode.RESERVATION_CONFLICT)

        updated = await self._reservation_repo.transition_status(
            reservation.id,
            expected_status=ReservationStatus.PENDING,
            target_status=ReservationStatus.APPROVED,
            now=now,
        )
        if not updated:
            raise BusinessException(ReservationApiCode.RESERVATION_STATUS_INVALID)

        await self._reservation_repo.add_log(
            ReservationLog(
                reservation_id=reservation.id,
                action=ReservationLogAction.APPROVE.value,
                from_status=ReservationStatus.PENDING.value,
                to_status=ReservationStatus.APPROVED.value,
                operator_id=operator_id,
                operator_type=operator_type.value,
                remark=remark,
            )
        )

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

        # 按实验室 ID 升序加锁, 避免跨多实验室批量审核产生锁顺序冲突
        locked_lab_ids = sorted({lab.id for _, lab in records_map.values()})
        for lab_id in locked_lab_ids:
            await self._reservation_repo.acquire_lab_lock(lab_id)

        succeeded_count = 0
        failed_items: list[BatchFailedItem] = []

        for rid in unique_ids:
            pair = records_map.get(rid)
            try:
                if pair is None:
                    raise BusinessException(ReservationApiCode.RESERVATION_NOT_FOUND)
                reservation, lab = pair
                await self._approve_one(operator_id, operator_type, reservation, lab, remark)
                succeeded_count += 1
            except BusinessException as exc:
                if fail_fast:
                    await self._session.rollback()
                    raise
                failed_items.append(
                    BatchFailedItem(id=str(rid), code=exc.api_code.code, message=exc.message)
                )

        if succeeded_count > 0:
            await self._session.commit()
        else:
            await self._session.rollback()
        return BatchPartialResponse(succeeded_count=succeeded_count, failed_items=failed_items)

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
        records_map = await self._reservation_repo.get_by_ids_with_lab(unique_ids)

        succeeded_count = 0
        failed_items: list[BatchFailedItem] = []

        for rid in unique_ids:
            pair = records_map.get(rid)
            try:
                if pair is None:
                    raise BusinessException(ReservationApiCode.RESERVATION_NOT_FOUND)
                reservation, _ = pair
                if reservation.status != ReservationStatus.PENDING:
                    raise BusinessException(ReservationApiCode.RESERVATION_STATUS_INVALID)

                updated = await self._reservation_repo.transition_status(
                    reservation.id,
                    expected_status=ReservationStatus.PENDING,
                    target_status=ReservationStatus.REJECTED,
                    now=utc_now(),
                )
                if not updated:
                    raise BusinessException(ReservationApiCode.RESERVATION_STATUS_INVALID)

                await self._reservation_repo.add_log(
                    ReservationLog(
                        reservation_id=reservation.id,
                        action=ReservationLogAction.REJECT.value,
                        from_status=ReservationStatus.PENDING.value,
                        to_status=ReservationStatus.REJECTED.value,
                        operator_id=operator_id,
                        operator_type=operator_type.value,
                        remark=remark,
                    )
                )
                succeeded_count += 1
            except BusinessException as exc:
                if fail_fast:
                    await self._session.rollback()
                    raise
                failed_items.append(
                    BatchFailedItem(id=str(rid), code=exc.api_code.code, message=exc.message)
                )

        if succeeded_count > 0:
            await self._session.commit()
        else:
            await self._session.rollback()
        return BatchPartialResponse(succeeded_count=succeeded_count, failed_items=failed_items)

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
