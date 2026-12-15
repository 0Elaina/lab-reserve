from typing import Annotated

from fastapi import APIRouter, Body, Depends, Path

from lab_reserve.common.pagination import PageResult
from lab_reserve.common.response import ApiResponse
from lab_reserve.common.schemas import BatchPartialResponse
from lab_reserve.core.auth import AuthContext, require_admin
from lab_reserve.modules.reservation.dependencies import get_reservation_review_service
from lab_reserve.modules.reservation.schemas.action_schemas import (
    ApproveReservationRequest,
    BatchApproveReservationRequest,
    BatchRejectReservationRequest,
    ForceCancelReservationRequest,
    RejectReservationRequest,
)
from lab_reserve.modules.reservation.schemas.reservation_schemas import (
    ReservationManageDetailResponse,
    ReservationManageListItemResponse,
    ReservationManageListQuery,
)
from lab_reserve.modules.reservation.services.reservation_review_service import (
    ReservationReviewService,
)

admin_router = APIRouter(
    prefix="/admin/reservations",
    tags=["管理端预约接口"],
    dependencies=[Depends(require_admin)],
)


@admin_router.get("", summary="分页查询全部预约记录")
async def list_reservations(
    query: Annotated[ReservationManageListQuery, Depends()],
    service: Annotated[ReservationReviewService, Depends(get_reservation_review_service)],
) -> ApiResponse[PageResult[ReservationManageListItemResponse]]:
    """管理端多条件分页查询全局预约列表"""
    data = await service.list_reservations(query)
    return ApiResponse.success(data)


@admin_router.post("/batch/approve", summary="批量审核通过预约")
async def batch_approve_reservations(
    request: BatchApproveReservationRequest,
    auth: Annotated[AuthContext, Depends(require_admin)],
    service: Annotated[ReservationReviewService, Depends(get_reservation_review_service)],
) -> ApiResponse[BatchPartialResponse]:
    """管理端批量审核通过预约 (部分成功型)"""
    data = await service.approve_by_ids(
        auth.account_id, auth.account_type, request.ids, request.remark
    )
    return ApiResponse.success(data)


@admin_router.post("/batch/reject", summary="批量审核驳回预约")
async def batch_reject_reservations(
    request: BatchRejectReservationRequest,
    auth: Annotated[AuthContext, Depends(require_admin)],
    service: Annotated[ReservationReviewService, Depends(get_reservation_review_service)],
) -> ApiResponse[BatchPartialResponse]:
    """管理端批量审核驳回预约 (部分成功型)"""
    data = await service.reject_by_ids(
        auth.account_id, auth.account_type, request.ids, request.remark
    )
    return ApiResponse.success(data)


@admin_router.get("/{reservation_id}", summary="获取预约详情")
async def get_reservation(
    reservation_id: Annotated[int, Path(ge=1)],
    service: Annotated[ReservationReviewService, Depends(get_reservation_review_service)],
) -> ApiResponse[ReservationManageDetailResponse]:
    """管理端查询单条预约详情及状态变更记录"""
    data = await service.get_reservation(reservation_id)
    return ApiResponse.success(data)


@admin_router.post("/{reservation_id}/approve", summary="审核通过预约")
async def approve_reservation(
    reservation_id: Annotated[int, Path(ge=1)],
    auth: Annotated[AuthContext, Depends(require_admin)],
    service: Annotated[ReservationReviewService, Depends(get_reservation_review_service)],
    request: Annotated[ApproveReservationRequest | None, Body()] = None,
) -> ApiResponse[None]:
    """管理端审核通过单条预约 (复用批量审核逻辑)"""
    payload = request or ApproveReservationRequest()
    await service.approve_by_ids(
        auth.account_id,
        auth.account_type,
        [reservation_id],
        payload.remark,
        fail_fast=True,
    )
    return ApiResponse.success()


@admin_router.post("/{reservation_id}/reject", summary="审核驳回预约")
async def reject_reservation(
    reservation_id: Annotated[int, Path(ge=1)],
    request: RejectReservationRequest,
    auth: Annotated[AuthContext, Depends(require_admin)],
    service: Annotated[ReservationReviewService, Depends(get_reservation_review_service)],
) -> ApiResponse[None]:
    """管理端审核驳回单条预约 (复用批量驳回逻辑)"""
    await service.reject_by_ids(
        auth.account_id,
        auth.account_type,
        [reservation_id],
        request.remark,
        fail_fast=True,
    )
    return ApiResponse.success()


@admin_router.post("/{reservation_id}/cancel", summary="管理端取消预约")
async def force_cancel_reservation(
    reservation_id: Annotated[int, Path(ge=1)],
    request: ForceCancelReservationRequest,
    auth: Annotated[AuthContext, Depends(require_admin)],
    service: Annotated[ReservationReviewService, Depends(get_reservation_review_service)],
) -> ApiResponse[None]:
    """管理端干预取消未结束的待审核或已通过预约"""
    await service.force_cancel_reservation(
        auth.account_id, auth.account_type, reservation_id, request
    )
    return ApiResponse.success()
