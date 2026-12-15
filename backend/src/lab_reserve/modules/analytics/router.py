from typing import Annotated

from fastapi import APIRouter, Depends

from lab_reserve.common.response import ApiResponse
from lab_reserve.core.auth import require_admin
from lab_reserve.modules.analytics.dependencies import get_analytics_service
from lab_reserve.modules.analytics.schemas import (
    AnalyticsOverviewResponse,
    CategoryDistributionResponse,
    DateRangeQuery,
    LabRankingQuery,
    LabRankingResponse,
    ReservationTrendsResponse,
    TrendsQuery,
)
from lab_reserve.modules.analytics.service import AnalyticsService

admin_router = APIRouter(
    prefix="/admin/analytics",
    tags=["管理端数据统计接口"],
    dependencies=[Depends(require_admin)],
)


@admin_router.get("/overview", summary="获取运营概览指标")
async def get_overview(
    query: Annotated[DateRangeQuery, Depends()],
    service: Annotated[AnalyticsService, Depends(get_analytics_service)],
) -> ApiResponse[AnalyticsOverviewResponse]:
    """管理端获取实验室、用户、待审核及时间窗内利用率概览"""
    data = await service.get_overview(query)
    return ApiResponse.success(data)


@admin_router.get("/trends", summary="获取预约趋势与状态分布")
async def get_trends(
    query: Annotated[TrendsQuery, Depends()],
    service: Annotated[AnalyticsService, Depends(get_analytics_service)],
) -> ApiResponse[ReservationTrendsResponse]:
    """管理端按日/周/月获取连续补零的预约趋势及状态分布"""
    data = await service.get_trends(query)
    return ApiResponse.success(data)


@admin_router.get("/lab-ranking", summary="获取实验室热度排行")
async def get_lab_ranking(
    query: Annotated[LabRankingQuery, Depends()],
    service: Annotated[AnalyticsService, Depends(get_analytics_service)],
) -> ApiResponse[LabRankingResponse]:
    """管理端按预约次数、使用时长或利用率获取实验室热度排行"""
    data = await service.get_lab_ranking(query)
    return ApiResponse.success(data)


@admin_router.get("/category-distribution", summary="获取分类使用分布")
async def get_category_distribution(
    query: Annotated[DateRangeQuery, Depends()],
    service: Annotated[AnalyticsService, Depends(get_analytics_service)],
) -> ApiResponse[CategoryDistributionResponse]:
    """管理端获取各实验室分类的预约次数、使用时长及占比分布"""
    data = await service.get_category_distribution(query)
    return ApiResponse.success(data)
