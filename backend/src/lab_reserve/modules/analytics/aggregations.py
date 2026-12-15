from collections.abc import Mapping, Sequence
from datetime import date, datetime, timedelta

from lab_reserve.common.utils.time_utils import to_app_tz
from lab_reserve.modules.analytics.enums import TrendGranularity
from lab_reserve.modules.analytics.schemas import StatusDistributionItem, TrendPointItem
from lab_reserve.modules.lab.models import LabOpenHour
from lab_reserve.modules.reservation.enums import ReservationStatus
from lab_reserve.modules.reservation.time_rules import merge_open_hours_for_date

# 2024-01-01 为周一, 用于按星期(1-7)复用开放时段合并逻辑
_REFERENCE_MONDAY = date(2024, 1, 1)


def calc_ratio(numerator: float, denominator: float) -> float:
    """计算 0~1 比例并保留 4 位小数, 分母非正时返回 0.0"""
    if denominator <= 0:
        return 0.0
    return round(numerator / denominator, 4)


def duration_hours(start_time: datetime, end_time: datetime) -> float:
    """计算时间区间对应的小时数"""
    return max((end_time - start_time).total_seconds(), 0.0) / 3600.0


def count_weekdays_in_range(start_date: date, end_date: date) -> dict[int, int]:
    """O(1) 统计闭区间 [start_date, end_date] 内周一(1)至周日(7)各自出现天数"""
    total_days = (end_date - start_date).days + 1
    full_weeks, remainder = divmod(total_days, 7)
    counts = {dow: full_weeks for dow in range(1, 8)}
    start_dow = start_date.isoweekday()
    for offset in range(remainder):
        dow = ((start_dow - 1 + offset) % 7) + 1
        counts[dow] += 1
    return counts


def compute_open_hours_by_lab(
    start_date: date,
    end_date: date,
    open_hours_by_lab: Mapping[int, Sequence[LabOpenHour]],
    *,
    lab_created_dates: Mapping[int, date] | None = None,
) -> dict[int, float]:
    """按当前周开放规则与实验室创建日期计算各实验室在时间窗内的理论总开放小时数"""
    result: dict[int, float] = {}
    for lab_id, open_hours in open_hours_by_lab.items():
        created_date = lab_created_dates.get(lab_id) if lab_created_dates else None
        effective_start = max(start_date, created_date) if created_date is not None else start_date
        if effective_start > end_date:
            result[lab_id] = 0.0
            continue

        weekday_counts = count_weekdays_in_range(effective_start, end_date)
        total_hours = 0.0
        for dow, days in weekday_counts.items():
            if days == 0:
                continue
            ref_date = _REFERENCE_MONDAY + timedelta(days=dow - 1)
            merged = merge_open_hours_for_date(ref_date, open_hours)
            daily_hours = sum(duration_hours(start, end) for start, end in merged)
            total_hours += daily_hours * days
        result[lab_id] = total_hours
    return result


def format_period_key(target_date: date, granularity: TrendGranularity) -> str:
    """将业务自然日格式化为对应粒度的趋势桶标识"""
    if granularity == TrendGranularity.DAY:
        return target_date.isoformat()
    if granularity == TrendGranularity.WEEK:
        iso = target_date.isocalendar()
        return f"{iso.year}-W{iso.week:02d}"
    return f"{target_date.year:04d}-{target_date.month:02d}"


def iter_period_keys(
    start_date: date,
    end_date: date,
    granularity: TrendGranularity,
) -> list[str]:
    """生成闭区间 [start_date, end_date] 内连续不间断的趋势桶标识列表"""
    keys: list[str] = []
    if granularity == TrendGranularity.DAY:
        cursor = start_date
        while cursor <= end_date:
            keys.append(cursor.isoformat())
            cursor += timedelta(days=1)
        return keys

    if granularity == TrendGranularity.WEEK:
        monday = start_date - timedelta(days=start_date.weekday())
        while monday <= end_date:
            keys.append(format_period_key(monday, TrendGranularity.WEEK))
            monday += timedelta(days=7)
        return keys

    year, month = start_date.year, start_date.month
    while (year, month) <= (end_date.year, end_date.month):
        keys.append(f"{year:04d}-{month:02d}")
        if month == 12:
            year += 1
            month = 1
        else:
            month += 1
    return keys


def build_trend_series(
    start_date: date,
    end_date: date,
    granularity: TrendGranularity,
    records: Sequence[tuple[int, str, datetime, datetime]],
) -> list[TrendPointItem]:
    """按业务时区将预约记录归桶并自动连续补零"""
    buckets: dict[str, dict[str, int]] = {
        key: {
            "total": 0,
            ReservationStatus.PENDING.value: 0,
            ReservationStatus.APPROVED.value: 0,
            ReservationStatus.REJECTED.value: 0,
            ReservationStatus.CANCELLED.value: 0,
        }
        for key in iter_period_keys(start_date, end_date, granularity)
    }

    for _, status, start_time, _ in records:
        period = format_period_key(to_app_tz(start_time).date(), granularity)
        bucket = buckets.get(period)
        if bucket is None:
            continue
        bucket["total"] += 1
        if status in bucket:
            bucket[status] += 1

    return [
        TrendPointItem(
            period=period,
            total=counts["total"],
            pending=counts[ReservationStatus.PENDING.value],
            approved=counts[ReservationStatus.APPROVED.value],
            rejected=counts[ReservationStatus.REJECTED.value],
            cancelled=counts[ReservationStatus.CANCELLED.value],
        )
        for period, counts in buckets.items()
    ]


def build_status_distribution(counts_by_status: Mapping[str, int]) -> list[StatusDistributionItem]:
    """固定按全部 4 个预约状态构建分布及占比列表"""
    total = sum(counts_by_status.values())
    return [
        StatusDistributionItem(
            status=status,
            count=counts_by_status.get(status.value, 0),
            ratio=calc_ratio(counts_by_status.get(status.value, 0), total),
        )
        for status in ReservationStatus
    ]
