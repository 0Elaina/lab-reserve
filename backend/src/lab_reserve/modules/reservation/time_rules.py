from collections.abc import Sequence
from datetime import UTC, date, datetime, time, timedelta

from lab_reserve.common.exception import BusinessException
from lab_reserve.common.utils.time_utils import get_app_timezone, to_app_tz
from lab_reserve.core.config import settings
from lab_reserve.modules.lab.models import LabOpenHour
from lab_reserve.modules.reservation.constants import ReservationApiCode


def get_local_day_bounds(target_date: date) -> tuple[datetime, datetime]:
    """返回指定本地自然日对应的 UTC 起止边界 [day_start, next_day_start)"""
    tz = get_app_timezone()
    local_start = datetime.combine(target_date, time.min, tzinfo=tz)
    local_end = datetime.combine(target_date + timedelta(days=1), time.min, tzinfo=tz)
    return local_start.astimezone(UTC), local_end.astimezone(UTC)


def _is_aligned_to_slot(value: datetime, slot_minutes: int) -> bool:
    if value.second != 0 or value.microsecond != 0:
        return False
    return (value.hour * 60 + value.minute) % slot_minutes == 0


def _align_up_to_slot(value: datetime, slot_minutes: int, *, strict: bool = False) -> datetime:
    day_start = value.replace(hour=0, minute=0, second=0, microsecond=0)
    elapsed_seconds = (value - day_start).total_seconds()
    step_seconds = slot_minutes * 60
    if strict:
        step = int(elapsed_seconds // step_seconds) + 1
    else:
        quotient, remainder = divmod(elapsed_seconds, step_seconds)
        step = int(quotient) + (1 if remainder > 0 else 0)
    return day_start + timedelta(seconds=step * step_seconds)


def _align_down_to_slot(value: datetime, slot_minutes: int) -> datetime:
    day_start = value.replace(hour=0, minute=0, second=0, microsecond=0)
    elapsed_seconds = (value - day_start).total_seconds()
    step_seconds = slot_minutes * 60
    step = int(elapsed_seconds // step_seconds)
    return day_start + timedelta(seconds=step * step_seconds)


def validate_reservation_window(
    start_time: datetime,
    end_time: datetime,
    *,
    now: datetime,
) -> tuple[datetime, datetime]:
    """校验预约起止时间是否满足步长、跨日、时长与提前天数规则, 返回业务时区时间对"""
    local_start = to_app_tz(start_time)
    local_end = to_app_tz(end_time)
    local_now = to_app_tz(now)

    if start_time <= now:
        raise BusinessException(
            ReservationApiCode.INVALID_RESERVATION_TIME,
            "预约开始时间必须晚于当前时间",
        )
    if local_start.date() != local_end.date():
        raise BusinessException(
            ReservationApiCode.INVALID_RESERVATION_TIME,
            "预约时段不能跨自然日",
        )

    advance_days = (local_start.date() - local_now.date()).days
    if advance_days > settings.RESERVATION_MAX_ADVANCE_DAYS:
        raise BusinessException(
            ReservationApiCode.INVALID_RESERVATION_TIME,
            f"最多只能提前 {settings.RESERVATION_MAX_ADVANCE_DAYS} 天预约",
        )

    slot_minutes = settings.RESERVATION_SLOT_MINUTES
    if not _is_aligned_to_slot(local_start, slot_minutes) or not _is_aligned_to_slot(
        local_end, slot_minutes
    ):
        raise BusinessException(
            ReservationApiCode.INVALID_RESERVATION_TIME,
            f"预约起止时间须按 {slot_minutes} 分钟对齐",
        )

    duration_minutes = int((end_time - start_time).total_seconds() // 60)
    if (
        duration_minutes < settings.RESERVATION_MIN_DURATION_MINUTES
        or duration_minutes > settings.RESERVATION_MAX_DURATION_MINUTES
    ):
        raise BusinessException(
            ReservationApiCode.INVALID_RESERVATION_TIME,
            f"单次预约时长须在 {settings.RESERVATION_MIN_DURATION_MINUTES}"
            f"~{settings.RESERVATION_MAX_DURATION_MINUTES} 分钟之间",
        )

    return local_start, local_end


def merge_open_hours_for_date(
    target_date: date,
    open_hours: Sequence[LabOpenHour],
) -> list[tuple[datetime, datetime]]:
    """提取指定日期对应星期的开放时间, 并合并首尾相接或重叠的区间"""
    tz = get_app_timezone()
    weekday = target_date.isoweekday()
    raw_ranges = [
        (
            datetime.combine(target_date, item.open_time, tzinfo=tz),
            datetime.combine(target_date, item.close_time, tzinfo=tz),
        )
        for item in open_hours
        if item.day_of_week == weekday
    ]
    if not raw_ranges:
        return []

    raw_ranges.sort(key=lambda pair: pair[0])
    merged: list[tuple[datetime, datetime]] = [raw_ranges[0]]
    for start, end in raw_ranges[1:]:
        prev_start, prev_end = merged[-1]
        if start <= prev_end:
            merged[-1] = (prev_start, max(prev_end, end))
        else:
            merged.append((start, end))
    return merged


def is_within_open_ranges(
    local_start: datetime,
    local_end: datetime,
    open_ranges: Sequence[tuple[datetime, datetime]],
) -> bool:
    """判断预约区间是否完全被某个已合并的开放区间覆盖"""
    return any(
        open_start <= local_start and local_end <= open_end for open_start, open_end in open_ranges
    )


def compute_available_ranges(
    open_ranges: Sequence[tuple[datetime, datetime]],
    occupied_ranges: Sequence[tuple[datetime, datetime]],
    *,
    now: datetime,
    slot_minutes: int,
    min_duration_minutes: int,
) -> list[tuple[datetime, datetime]]:
    """从当日开放区间扣除已过时间与已占用区间, 并按步长对齐后返回可预约区间"""
    if not open_ranges:
        return []

    min_bookable_start = _align_up_to_slot(to_app_tz(now), slot_minutes, strict=True)
    min_duration = timedelta(minutes=min_duration_minutes)

    normalized_occupied = sorted(
        (to_app_tz(start), to_app_tz(end)) for start, end in occupied_ranges
    )

    available: list[tuple[datetime, datetime]] = []
    for open_start, open_end in open_ranges:
        # 裁掉已过时间并将可约窗口收紧至步长边界内
        window_start = _align_up_to_slot(max(open_start, min_bookable_start), slot_minutes)
        window_end = _align_down_to_slot(open_end, slot_minutes)
        if window_end - window_start < min_duration:
            continue

        segments: list[tuple[datetime, datetime]] = [(window_start, window_end)]
        for occ_start, occ_end in normalized_occupied:
            next_segments: list[tuple[datetime, datetime]] = []
            for seg_start, seg_end in segments:
                if occ_end <= seg_start or occ_start >= seg_end:
                    next_segments.append((seg_start, seg_end))
                    continue
                if occ_start > seg_start:
                    left_end = _align_down_to_slot(occ_start, slot_minutes)
                    if left_end > seg_start:
                        next_segments.append((seg_start, left_end))
                if occ_end < seg_end:
                    right_start = _align_up_to_slot(occ_end, slot_minutes)
                    if seg_end > right_start:
                        next_segments.append((right_start, seg_end))
            segments = next_segments

        for seg_start, seg_end in segments:
            if seg_end - seg_start >= min_duration:
                available.append((seg_start, seg_end))

    return available
