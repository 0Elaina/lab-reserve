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
from lab_reserve.modules.reservation.schemas.action_schemas import AdminCancelReservationRequest
from lab_reserve.modules.reservation.schemas.reservation_schemas import (
    AdminReservationDetailResponse,
    AdminReservationListItemResponse,
    AdminReservationListQuery,
    ReservationLogItem,
)


class ReservationAdminService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._reservation_repo = ReservationRepository(session)

    async def list_reservations(
        self, query: AdminReservationListQuery
    ) -> PageResult[AdminReservationListItemResponse]:
        """管理端多条件分页查询全局预约记录"""
        stmt = self._reservation_repo.build_admin_list_query(query)
        return await paginate_query(
            self._session,
            stmt,
            query,
            transformer=lambda rows: [
                AdminReservationListItemResponse.of_admin(reservation, lab=lab, user=user)
                for reservation, lab, user in rows
            ],
        )

    async def get_reservation(self, reservation_id: int) -> AdminReservationDetailResponse:
        """管理端查询单条预约详情及完整状态变更流水"""
        row = await self._reservation_repo.get_with_lab_and_user(reservation_id)
        if row is None:
            raise BusinessException(ReservationApiCode.RESERVATION_NOT_FOUND)

        reservation, lab, user = row
        logs = await self._reservation_repo.list_logs_with_operator(reservation.id)
        log_items = [ReservationLogItem.of(log, operator_name=name) for log, name in logs]
        return AdminReservationDetailResponse.of_admin_detail(
            reservation, lab=lab, user=user, logs=log_items
        )

    async def _approve_one(
        self,
        admin_id: int,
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

        reservation.status = ReservationStatus.APPROVED.value
        await self._reservation_repo.add_log(
            ReservationLog(
                reservation_id=reservation.id,
                action=ReservationLogAction.APPROVE.value,
                from_status=ReservationStatus.PENDING.value,
                to_status=ReservationStatus.APPROVED.value,
                operator_id=admin_id,
                operator_type=AccountType.ADMIN.value,
                remark=remark,
            )
        )

    async def approve_by_ids(
        self,
        admin_id: int,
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
                await self._approve_one(admin_id, reservation, lab, remark)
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
        admin_id: int,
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

                reservation.status = ReservationStatus.REJECTED.value
                await self._reservation_repo.add_log(
                    ReservationLog(
                        reservation_id=reservation.id,
                        action=ReservationLogAction.REJECT.value,
                        from_status=ReservationStatus.PENDING.value,
                        to_status=ReservationStatus.REJECTED.value,
                        operator_id=admin_id,
                        operator_type=AccountType.ADMIN.value,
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

    async def cancel_reservation(
        self,
        admin_id: int,
        reservation_id: int,
        request: AdminCancelReservationRequest,
    ) -> None:
        """管理端干预取消未结束的待审核或已通过预约"""
        reservation = await self._reservation_repo.get_by_id(reservation_id)
        if reservation is None:
            raise BusinessException(ReservationApiCode.RESERVATION_NOT_FOUND)

        old_status = reservation.status
        if old_status not in (ReservationStatus.PENDING, ReservationStatus.APPROVED):
            raise BusinessException(ReservationApiCode.RESERVATION_STATUS_INVALID)

        if utc_now() >= reservation.end_time:
            raise BusinessException(
                ReservationApiCode.RESERVATION_EXPIRED,
                "预约已结束, 无法取消",
            )

        reservation.status = ReservationStatus.CANCELLED.value
        await self._reservation_repo.add_log(
            ReservationLog(
                reservation_id=reservation.id,
                action=ReservationLogAction.CANCEL_BY_ADMIN.value,
                from_status=old_status,
                to_status=ReservationStatus.CANCELLED.value,
                operator_id=admin_id,
                operator_type=AccountType.ADMIN.value,
                remark=request.reason,
            )
        )
        await self._session.commit()
