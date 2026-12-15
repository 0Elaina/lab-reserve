from datetime import date, timedelta
from typing import Self

from fastapi import Query
from pydantic import BaseModel, model_validator

from lab_reserve.common.api_code import CommonApiCode
from lab_reserve.common.exception import BusinessException
from lab_reserve.modules.analytics.enums import LabRankingSortBy, TrendGranularity
from lab_reserve.modules.reservation.enums import ReservationStatus

DEFAULT_ANALYTICS_RANGE_DAYS = 30
MAX_ANALYTICS_RANGE_DAYS = 366


class DateRangeQuery(BaseModel):
    start_date: date | None = Query(None)
    end_date: date | None = Query(None)

    @model_validator(mode="after")
    def _validate_explicit_range(self) -> Self:
        if self.start_date is not None and self.end_date is not None:
            if self.start_date > self.end_date:
                raise ValueError("开始日期不能晚于结束日期")
            if (self.end_date - self.start_date).days + 1 > MAX_ANALYTICS_RANGE_DAYS:
                raise ValueError(f"统计时间跨度不能超过 {MAX_ANALYTICS_RANGE_DAYS} 天")
        return self

    def resolve_range(self, *, today: date) -> tuple[date, date]:
        """解析统计起止自然日, 未传时默认最近 30 天 (含今日)"""
        default_delta = timedelta(days=DEFAULT_ANALYTICS_RANGE_DAYS - 1)
        if self.start_date is None and self.end_date is None:
            return today - default_delta, today
        if self.start_date is not None and self.end_date is None:
            resolved_end = today if self.start_date <= today else self.start_date + default_delta
            if (resolved_end - self.start_date).days + 1 > MAX_ANALYTICS_RANGE_DAYS:
                raise BusinessException(
                    CommonApiCode.BAD_REQUEST,
                    f"统计时间跨度不能超过 {MAX_ANALYTICS_RANGE_DAYS} 天",
                )
            return self.start_date, resolved_end
        if self.start_date is None and self.end_date is not None:
            return self.end_date - default_delta, self.end_date
        assert self.start_date is not None and self.end_date is not None
        return self.start_date, self.end_date


class TrendsQuery(DateRangeQuery):
    granularity: TrendGranularity = Query(TrendGranularity.DAY)


class LabRankingQuery(DateRangeQuery):
    sort_by: LabRankingSortBy = Query(LabRankingSortBy.RESERVATION_COUNT)
    limit: int = Query(10, ge=1, le=50)


class AnalyticsOverviewResponse(BaseModel):
    start_date: date
    end_date: date
    total_labs: int
    available_labs: int
    maintenance_labs: int
    disabled_labs: int
    total_users: int
    pending_reservations: int
    period_reservations: int
    period_approved_reservations: int
    approval_rate: float
    approved_hours: float
    utilization_rate: float


class TrendPointItem(BaseModel):
    period: str
    total: int
    pending: int
    approved: int
    rejected: int
    cancelled: int


class StatusDistributionItem(BaseModel):
    status: ReservationStatus
    count: int
    ratio: float


class ReservationTrendsResponse(BaseModel):
    start_date: date
    end_date: date
    granularity: TrendGranularity
    series: list[TrendPointItem]
    status_distribution: list[StatusDistributionItem]


class LabRankingItem(BaseModel):
    lab_id: str
    lab_name: str
    category_name: str
    reservation_count: int
    approved_count: int
    approved_hours: float
    utilization_rate: float


class LabRankingResponse(BaseModel):
    start_date: date
    end_date: date
    sort_by: LabRankingSortBy
    items: list[LabRankingItem]


class CategoryDistributionItem(BaseModel):
    category_id: str
    category_name: str
    lab_count: int
    reservation_count: int
    approved_count: int
    approved_hours: float
    reservation_ratio: float
    hours_ratio: float


class CategoryDistributionResponse(BaseModel):
    start_date: date
    end_date: date
    items: list[CategoryDistributionItem]
