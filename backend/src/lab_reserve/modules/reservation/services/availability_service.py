from datetime import date, timedelta

from sqlalchemy.ext.asyncio import AsyncSession

from lab_reserve.common.exception import BusinessException
from lab_reserve.common.utils.time_utils import to_app_tz, utc_now
from lab_reserve.core.config import settings
from lab_reserve.modules.lab.constants import LabApiCode
from lab_reserve.modules.lab.enums import LabStatus
from lab_reserve.modules.lab.repositories.lab_repository import LabRepository
from lab_reserve.modules.reservation.enums import ReservationStatus
from lab_reserve.modules.reservation.repository import ReservationRepository
from lab_reserve.modules.reservation.schemas.availability_schemas import (
    LabAvailabilityResponse,
    OccupiedTimeRangeItem,
    TimeRangeItem,
)
from lab_reserve.modules.reservation.time_rules import (
    compute_available_ranges,
    get_local_day_bounds,
    merge_open_hours_for_date,
)


class LabAvailabilityService:
    def __init__(self, session: AsyncSession) -> None:
        self._lab_repo = LabRepository(session)
        self._reservation_repo = ReservationRepository(session)

    async def get_daily_availability(
        self, lab_id: int, target_date: date
    ) -> LabAvailabilityResponse:
        """查询指定实验室在某业务自然日的开放、已占用与可预约时间区间"""
        lab = await self._lab_repo.get_by_id(lab_id)
        if lab is None or lab.status == LabStatus.DISABLED:
            raise BusinessException(LabApiCode.LAB_NOT_FOUND)

        now = utc_now()
        open_hours = await self._lab_repo.list_open_hours(lab.id)
        open_ranges = merge_open_hours_for_date(target_date, open_hours)

        day_start_utc, day_end_utc = get_local_day_bounds(target_date)
        occupied_records = await self._reservation_repo.list_occupied_for_range(
            lab.id, day_start_utc, day_end_utc, now=now
        )

        occupied_items = [
            OccupiedTimeRangeItem(
                start_time=to_app_tz(record.start_time),
                end_time=to_app_tz(record.end_time),
                status=ReservationStatus(record.status),
            )
            for record in occupied_records
        ]

        max_bookable_date = to_app_tz(now).date() + timedelta(
            days=settings.RESERVATION_MAX_ADVANCE_DAYS
        )
        if lab.status != LabStatus.AVAILABLE or target_date > max_bookable_date:
            available_ranges = []
        else:
            available_ranges = compute_available_ranges(
                open_ranges,
                [(record.start_time, record.end_time) for record in occupied_records],
                now=now,
                slot_minutes=settings.RESERVATION_SLOT_MINUTES,
                min_duration_minutes=settings.RESERVATION_MIN_DURATION_MINUTES,
            )

        return LabAvailabilityResponse(
            lab_id=str(lab.id),
            lab_status=LabStatus(lab.status),
            date=target_date,
            timezone=settings.APP_TIMEZONE,
            slot_minutes=settings.RESERVATION_SLOT_MINUTES,
            open_ranges=[
                TimeRangeItem(start_time=start, end_time=end) for start, end in open_ranges
            ],
            occupied_ranges=occupied_items,
            available_ranges=[
                TimeRangeItem(start_time=start, end_time=end) for start, end in available_ranges
            ],
        )
