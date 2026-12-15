from datetime import date
from typing import Annotated

from fastapi import APIRouter, Body, Depends, Path, Query

from lab_reserve.common.pagination import PageResult
from lab_reserve.common.response import ApiResponse
from lab_reserve.common.schemas import CreatedIdResponse
from lab_reserve.core.auth import AuthContext, require_user
from lab_reserve.modules.reservation.dependencies import (
    get_lab_availability_service,
    get_reservation_service,
)
from lab_reserve.modules.reservation.schemas.action_schemas import CancelReservationRequest
from lab_reserve.modules.reservation.schemas.availability_schemas import LabAvailabilityResponse
from lab_reserve.modules.reservation.schemas.reservation_schemas import (
    CreateReservationRequest,
    ReservationDetailResponse,
    ReservationListItemResponse,
    ReservationListQuery,
)
from lab_reserve.modules.reservation.services.availability_service import LabAvailabilityService
from lab_reserve.modules.reservation.services.reservation_service import ReservationService

availability_router = APIRouter(prefix="/labs", tags=["实验室接口"])
router = APIRouter(
    prefix="/reservations",
    tags=["预约接口"],
    dependencies=[Depends(require_user)],
)


@availability_router.get("/{lab_id}/availability", summary="查询实验室当日可预约时段")
async def get_lab_availability(
    lab_id: Annotated[int, Path(ge=1)],
    target_date: Annotated[date, Query(alias="date")],
    service: Annotated[LabAvailabilityService, Depends(get_lab_availability_service)],
) -> ApiResponse[LabAvailabilityResponse]:
    """公开查询实验室指定业务自然日的开放、已占用与可预约时段"""
    data = await service.get_daily_availability(lab_id, target_date)
    return ApiResponse.success(data)


@router.post("", summary="提交预约申请")
async def create_reservation(
    request: CreateReservationRequest,
    auth: Annotated[AuthContext, Depends(require_user)],
    service: Annotated[ReservationService, Depends(get_reservation_service)],
) -> ApiResponse[CreatedIdResponse]:
    """普通用户提交实验室预约申请"""
    data = await service.create_reservation(
        auth.account_id, request, operator_type=auth.account_type
    )
    return ApiResponse.success(data)


@router.get("", summary="分页查询本人预约记录")
async def list_my_reservations(
    query: Annotated[ReservationListQuery, Depends()],
    auth: Annotated[AuthContext, Depends(require_user)],
    service: Annotated[ReservationService, Depends(get_reservation_service)],
) -> ApiResponse[PageResult[ReservationListItemResponse]]:
    """普通用户分页查询本人预约列表"""
    data = await service.list_applicant_reservations(auth.account_id, query)
    return ApiResponse.success(data)


@router.get("/{reservation_id}", summary="获取本人预约详情")
async def get_my_reservation(
    reservation_id: Annotated[int, Path(ge=1)],
    auth: Annotated[AuthContext, Depends(require_user)],
    service: Annotated[ReservationService, Depends(get_reservation_service)],
) -> ApiResponse[ReservationDetailResponse]:
    """普通用户查看本人单条预约详情及状态变更记录"""
    data = await service.get_applicant_reservation(auth.account_id, reservation_id)
    return ApiResponse.success(data)


@router.post("/{reservation_id}/cancel", summary="取消本人预约")
async def cancel_my_reservation(
    reservation_id: Annotated[int, Path(ge=1)],
    auth: Annotated[AuthContext, Depends(require_user)],
    service: Annotated[ReservationService, Depends(get_reservation_service)],
    request: Annotated[CancelReservationRequest | None, Body()] = None,
) -> ApiResponse[None]:
    """普通用户取消本人待审核或未开始的已通过预约"""
    await service.cancel_reservation(
        auth.account_id,
        reservation_id,
        request or CancelReservationRequest(),
        operator_type=auth.account_type,
    )
    return ApiResponse.success()
