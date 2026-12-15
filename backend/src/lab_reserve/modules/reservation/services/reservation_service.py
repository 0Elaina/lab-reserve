from sqlalchemy.ext.asyncio import AsyncSession

from lab_reserve.common.api_code import CommonApiCode
from lab_reserve.common.enums import AccountType
from lab_reserve.common.exception import BusinessException
from lab_reserve.common.pagination import PageResult, paginate_query
from lab_reserve.common.schemas import CreatedIdResponse
from lab_reserve.common.utils.time_utils import utc_now
from lab_reserve.core.config import settings
from lab_reserve.modules.lab.constants import LabApiCode
from lab_reserve.modules.lab.enums import LabStatus
from lab_reserve.modules.lab.repositories.lab_repository import LabRepository
from lab_reserve.modules.reservation.constants import ReservationApiCode
from lab_reserve.modules.reservation.enums import ReservationLogAction, ReservationStatus
from lab_reserve.modules.reservation.models import Reservation, ReservationLog
from lab_reserve.modules.reservation.repository import ReservationRepository
from lab_reserve.modules.reservation.schemas.action_schemas import CancelReservationRequest
from lab_reserve.modules.reservation.schemas.reservation_schemas import (
    CreateReservationRequest,
    ReservationDetailResponse,
    ReservationListItemResponse,
    ReservationListQuery,
    ReservationLogItem,
)
from lab_reserve.modules.reservation.time_rules import (
    is_within_open_ranges,
    merge_open_hours_for_date,
    validate_reservation_window,
)
from lab_reserve.modules.user.constants import UserApiCode
from lab_reserve.modules.user.enums import AccountStatus
from lab_reserve.modules.user.repository import UserAccountRepository


class ReservationService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._reservation_repo = ReservationRepository(session)
        self._lab_repo = LabRepository(session)
        self._user_repo = UserAccountRepository(session)

    async def create_reservation(
        self,
        applicant_id: int,
        request: CreateReservationRequest,
        *,
        operator_type: AccountType,
    ) -> CreatedIdResponse:
        """提交预约申请并写入初始提交流水"""
        now = utc_now()
        # 先做纯内存时间规则校验, 减少无效写锁竞争
        local_start, local_end = validate_reservation_window(
            request.start_time, request.end_time, now=now
        )

        # 在事务首个读操作前加实验室写锁, 串行化冲突校验与写入
        await self._reservation_repo.acquire_lab_lock(request.lab_id)

        account = await self._user_repo.get_by_id(applicant_id)
        if account is None:
            raise BusinessException(UserApiCode.USER_NOT_FOUND)
        if account.status != AccountStatus.ACTIVE:
            raise BusinessException(CommonApiCode.ACCOUNT_DISABLED)

        lab = await self._lab_repo.get_by_id(request.lab_id)
        if lab is None or lab.status == LabStatus.DISABLED:
            raise BusinessException(LabApiCode.LAB_NOT_FOUND)
        if lab.status != LabStatus.AVAILABLE:
            raise BusinessException(ReservationApiCode.LAB_UNAVAILABLE)

        if request.attendee_count > lab.capacity:
            raise BusinessException(ReservationApiCode.EXCEEDS_LAB_CAPACITY)

        open_hours = await self._lab_repo.list_open_hours(lab.id)
        open_ranges = merge_open_hours_for_date(local_start.date(), open_hours)
        if not is_within_open_ranges(local_start, local_end, open_ranges):
            raise BusinessException(ReservationApiCode.OUTSIDE_OPEN_HOURS)

        active_count = await self._reservation_repo.count_applicant_active(applicant_id, now=now)
        if active_count >= settings.RESERVATION_MAX_ACTIVE_PER_USER:
            raise BusinessException(ReservationApiCode.RESERVATION_LIMIT_EXCEEDED)

        if await self._reservation_repo.has_time_conflict(
            lab.id, request.start_time, request.end_time, now=now
        ):
            raise BusinessException(ReservationApiCode.RESERVATION_CONFLICT)

        reservation = Reservation(
            lab_id=lab.id,
            user_id=applicant_id,
            start_time=request.start_time,
            end_time=request.end_time,
            attendee_count=request.attendee_count,
            purpose=request.purpose,
            status=ReservationStatus.PENDING.value,
        )
        submit_log = ReservationLog(
            action=ReservationLogAction.SUBMIT.value,
            from_status=None,
            to_status=ReservationStatus.PENDING.value,
            operator_id=applicant_id,
            operator_type=operator_type.value,
            remark=None,
        )
        await self._reservation_repo.create(reservation, submit_log)
        await self._session.commit()
        return CreatedIdResponse(id=str(reservation.id))

    async def list_applicant_reservations(
        self, applicant_id: int, query: ReservationListQuery
    ) -> PageResult[ReservationListItemResponse]:
        """分页查询指定申请人的预约记录"""
        stmt = self._reservation_repo.build_applicant_list_query(applicant_id, query)
        return await paginate_query(
            self._session,
            stmt,
            query,
            transformer=lambda rows: [
                ReservationListItemResponse.of(reservation, lab=lab) for reservation, lab in rows
            ],
        )

    async def get_applicant_reservation(
        self, applicant_id: int, reservation_id: int
    ) -> ReservationDetailResponse:
        """查询指定申请人的单条预约详情及状态变更记录"""
        row = await self._reservation_repo.get_with_lab(reservation_id, user_id=applicant_id)
        if row is None:
            raise BusinessException(ReservationApiCode.RESERVATION_NOT_FOUND)

        reservation, lab = row
        logs = await self._reservation_repo.list_logs_with_operator(reservation.id)
        log_items = [ReservationLogItem.of(log, operator_name=name) for log, name in logs]
        return ReservationDetailResponse.of_detail(reservation, lab=lab, logs=log_items)

    async def cancel_reservation(
        self,
        applicant_id: int,
        reservation_id: int,
        request: CancelReservationRequest,
        *,
        operator_type: AccountType,
    ) -> None:
        """主动取消本人符合条件的预约"""
        row = await self._reservation_repo.get_with_lab(reservation_id, user_id=applicant_id)
        if row is None:
            raise BusinessException(ReservationApiCode.RESERVATION_NOT_FOUND)

        reservation, _ = row
        now = utc_now()
        old_status = reservation.status

        if old_status == ReservationStatus.APPROVED:
            if now >= reservation.start_time:
                raise BusinessException(
                    ReservationApiCode.RESERVATION_EXPIRED,
                    "预约已开始, 无法自行取消",
                )
        elif old_status != ReservationStatus.PENDING:
            raise BusinessException(ReservationApiCode.RESERVATION_STATUS_INVALID)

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
                action=ReservationLogAction.CANCEL.value,
                from_status=old_status,
                to_status=ReservationStatus.CANCELLED.value,
                operator_id=applicant_id,
                operator_type=operator_type.value,
                remark=request.reason,
            )
        )
        await self._session.commit()
