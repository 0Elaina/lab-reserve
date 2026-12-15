from collections import Counter, defaultdict
from datetime import date, datetime

from sqlalchemy.ext.asyncio import AsyncSession

from lab_reserve.common.utils.time_utils import to_app_tz, utc_now
from lab_reserve.modules.analytics.aggregations import (
    build_status_distribution,
    build_trend_series,
    calc_ratio,
    compute_open_hours_by_lab,
    duration_hours,
)
from lab_reserve.modules.analytics.enums import LabRankingSortBy
from lab_reserve.modules.analytics.repository import AnalyticsRepository
from lab_reserve.modules.analytics.schemas import (
    AnalyticsOverviewResponse,
    CategoryDistributionItem,
    CategoryDistributionResponse,
    DateRangeQuery,
    LabRankingItem,
    LabRankingQuery,
    LabRankingResponse,
    ReservationTrendsResponse,
    TrendsQuery,
)
from lab_reserve.modules.lab.enums import LabStatus
from lab_reserve.modules.lab.repositories.lab_repository import LabRepository
from lab_reserve.modules.reservation.enums import ReservationStatus
from lab_reserve.modules.reservation.time_rules import get_local_day_bounds


class AnalyticsService:
    def __init__(self, session: AsyncSession) -> None:
        self._analytics_repo = AnalyticsRepository(session)
        self._lab_repo = LabRepository(session)

    @staticmethod
    def _resolve_window(query: DateRangeQuery) -> tuple[date, date, datetime, datetime]:
        today = to_app_tz(utc_now()).date()
        start_date, end_date = query.resolve_range(today=today)
        range_start_utc, _ = get_local_day_bounds(start_date)
        _, range_end_utc = get_local_day_bounds(end_date)
        return start_date, end_date, range_start_utc, range_end_utc

    async def get_overview(self, query: DateRangeQuery) -> AnalyticsOverviewResponse:
        """汇总实时运营快照与时间窗内预约及利用率指标"""
        start_date, end_date, range_start_utc, range_end_utc = self._resolve_window(query)

        lab_counts = await self._analytics_repo.count_labs_by_status()
        available_labs = lab_counts.get(LabStatus.AVAILABLE.value, 0)
        maintenance_labs = lab_counts.get(LabStatus.MAINTENANCE.value, 0)
        disabled_labs = lab_counts.get(LabStatus.DISABLED.value, 0)
        total_labs = available_labs + maintenance_labs + disabled_labs

        total_users = await self._analytics_repo.count_regular_users()
        pending_reservations = await self._analytics_repo.count_pending_reservations()

        active_labs = await self._analytics_repo.list_active_labs()
        active_lab_ids = [lab_id for lab_id, _ in active_labs]
        active_lab_set = set(active_lab_ids)
        lab_created_dates = {
            lab_id: to_app_tz(created_at).date() for lab_id, created_at in active_labs
        }
        open_hours_by_lab = await self._lab_repo.list_open_hours_by_lab_ids(active_lab_ids)
        total_open_hours = sum(
            compute_open_hours_by_lab(
                start_date,
                end_date,
                open_hours_by_lab,
                lab_created_dates=lab_created_dates,
            ).values()
        )

        records = await self._analytics_repo.list_reservation_metrics(
            range_start_utc, range_end_utc
        )
        approved_count = 0
        rejected_count = 0
        approved_hours = 0.0
        active_approved_hours = 0.0
        for lab_id, status, start_time, end_time in records:
            if status == ReservationStatus.APPROVED:
                hours = duration_hours(start_time, end_time)
                approved_count += 1
                approved_hours += hours
                if lab_id in active_lab_set:
                    active_approved_hours += hours
            elif status == ReservationStatus.REJECTED:
                rejected_count += 1

        return AnalyticsOverviewResponse(
            start_date=start_date,
            end_date=end_date,
            total_labs=total_labs,
            available_labs=available_labs,
            maintenance_labs=maintenance_labs,
            disabled_labs=disabled_labs,
            total_users=total_users,
            pending_reservations=pending_reservations,
            period_reservations=len(records),
            period_approved_reservations=approved_count,
            approval_rate=calc_ratio(approved_count, approved_count + rejected_count),
            approved_hours=round(approved_hours, 2),
            utilization_rate=calc_ratio(active_approved_hours, total_open_hours),
        )

    async def get_trends(self, query: TrendsQuery) -> ReservationTrendsResponse:
        """按日/周/月统计预约趋势与时间窗内状态分布"""
        start_date, end_date, range_start_utc, range_end_utc = self._resolve_window(query)
        records = await self._analytics_repo.list_reservation_metrics(
            range_start_utc, range_end_utc
        )
        series = build_trend_series(start_date, end_date, query.granularity, records)
        counts_by_status = Counter(status for _, status, _, _ in records)
        status_distribution = build_status_distribution(counts_by_status)
        return ReservationTrendsResponse(
            start_date=start_date,
            end_date=end_date,
            granularity=query.granularity,
            series=series,
            status_distribution=status_distribution,
        )

    async def get_lab_ranking(self, query: LabRankingQuery) -> LabRankingResponse:
        """统计实验室热度排行 (申请次数全状态, 时长与利用率仅统计 approved)"""
        start_date, end_date, range_start_utc, range_end_utc = self._resolve_window(query)
        labs = await self._analytics_repo.list_labs_with_category()
        records = await self._analytics_repo.list_reservation_metrics(
            range_start_utc, range_end_utc
        )

        total_by_lab: dict[int, int] = defaultdict(int)
        approved_by_lab: dict[int, int] = defaultdict(int)
        hours_by_lab: dict[int, float] = defaultdict(float)
        for lab_id, status, start_time, end_time in records:
            total_by_lab[lab_id] += 1
            if status == ReservationStatus.APPROVED:
                approved_by_lab[lab_id] += 1
                hours_by_lab[lab_id] += duration_hours(start_time, end_time)

        active_lab_ids = [
            lab_id for lab_id, _, _, _, status, _ in labs if status != LabStatus.DISABLED
        ]
        lab_created_dates = {
            lab_id: to_app_tz(created_at).date()
            for lab_id, _, _, _, status, created_at in labs
            if status != LabStatus.DISABLED
        }
        open_hours_by_lab = await self._lab_repo.list_open_hours_by_lab_ids(active_lab_ids)
        open_hours_map = compute_open_hours_by_lab(
            start_date,
            end_date,
            open_hours_by_lab,
            lab_created_dates=lab_created_dates,
        )

        items = [
            LabRankingItem(
                lab_id=str(lab_id),
                lab_name=lab_name,
                category_name=category_name,
                reservation_count=total_by_lab[lab_id],
                approved_count=approved_by_lab[lab_id],
                approved_hours=round(hours_by_lab[lab_id], 2),
                utilization_rate=calc_ratio(hours_by_lab[lab_id], open_hours_map.get(lab_id, 0.0)),
            )
            for lab_id, lab_name, _, category_name, _, _ in labs
        ]

        if query.sort_by == LabRankingSortBy.APPROVED_HOURS:
            items.sort(key=lambda x: (-x.approved_hours, -x.reservation_count, int(x.lab_id)))
        elif query.sort_by == LabRankingSortBy.UTILIZATION_RATE:
            items.sort(key=lambda x: (-x.utilization_rate, -x.approved_hours, int(x.lab_id)))
        else:
            items.sort(key=lambda x: (-x.reservation_count, -x.approved_hours, int(x.lab_id)))

        return LabRankingResponse(
            start_date=start_date,
            end_date=end_date,
            sort_by=query.sort_by,
            items=items[: query.limit],
        )

    async def get_category_distribution(
        self, query: DateRangeQuery
    ) -> CategoryDistributionResponse:
        """统计各实验室分类的使用分布及占比 (包含 0 预约分类)"""
        start_date, end_date, range_start_utc, range_end_utc = self._resolve_window(query)
        categories = await self._analytics_repo.list_categories_with_lab_count()
        labs = await self._analytics_repo.list_labs_with_category()
        lab_to_category = {lab_id: category_id for lab_id, _, category_id, _, _, _ in labs}

        records = await self._analytics_repo.list_reservation_metrics(
            range_start_utc, range_end_utc
        )
        total_by_cat: dict[int, int] = defaultdict(int)
        approved_by_cat: dict[int, int] = defaultdict(int)
        hours_by_cat: dict[int, float] = defaultdict(float)

        for lab_id, status, start_time, end_time in records:
            cat_id = lab_to_category.get(lab_id)
            if cat_id is None:
                continue
            total_by_cat[cat_id] += 1
            if status == ReservationStatus.APPROVED:
                approved_by_cat[cat_id] += 1
                hours_by_cat[cat_id] += duration_hours(start_time, end_time)

        grand_total = sum(total_by_cat.values())
        grand_hours = sum(hours_by_cat.values())

        items = [
            CategoryDistributionItem(
                category_id=str(cat_id),
                category_name=cat_name,
                lab_count=lab_count,
                reservation_count=total_by_cat[cat_id],
                approved_count=approved_by_cat[cat_id],
                approved_hours=round(hours_by_cat[cat_id], 2),
                reservation_ratio=calc_ratio(total_by_cat[cat_id], grand_total),
                hours_ratio=calc_ratio(hours_by_cat[cat_id], grand_hours),
            )
            for cat_id, cat_name, lab_count in categories
        ]
        items.sort(key=lambda x: (-x.reservation_count, -x.approved_hours, int(x.category_id)))

        return CategoryDistributionResponse(
            start_date=start_date,
            end_date=end_date,
            items=items,
        )
