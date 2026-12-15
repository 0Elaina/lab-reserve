from typing import Annotated

from fastapi import APIRouter, Depends, Path

from lab_reserve.common.pagination import PageResult
from lab_reserve.common.response import ApiResponse
from lab_reserve.common.schemas import BatchAffectedResponse, CreatedIdResponse
from lab_reserve.core.auth import require_admin
from lab_reserve.modules.lab.dependencies import get_lab_service
from lab_reserve.modules.lab.schemas.lab_schemas import (
    BatchLabIdsRequest,
    BatchUpdateLabStatusRequest,
    LabDetailResponse,
    LabListItemResponse,
    LabListQuery,
    LabManageDetailResponse,
    LabUpsertRequest,
    ReplaceLabOpenHoursRequest,
    UpdateLabStatusRequest,
)
from lab_reserve.modules.lab.services.lab_service import LabService

router = APIRouter(prefix="/labs", tags=["实验室接口"])
admin_router = APIRouter(
    prefix="/admin/labs",
    tags=["管理端实验室接口"],
    dependencies=[Depends(require_admin)],
)


@router.get("", summary="分页查询实验室列表")
async def list_public_labs(
    query: Annotated[LabListQuery, Depends()],
    service: Annotated[LabService, Depends(get_lab_service)],
) -> ApiResponse[PageResult[LabListItemResponse]]:
    """C 端分页查询实验室列表 (自动过滤已停用实验室)"""
    data = await service.list_labs(query, exclude_disabled=True)
    return ApiResponse.success(data)


@router.get("/{lab_id}", summary="获取实验室详情")
async def get_public_lab(
    lab_id: Annotated[int, Path(ge=1)],
    service: Annotated[LabService, Depends(get_lab_service)],
) -> ApiResponse[LabDetailResponse]:
    """C 端获取实验室详情 (隐藏已停用实验室与内部 cover_key)"""
    data = await service.get_lab(lab_id, exclude_disabled=True)
    return ApiResponse[LabDetailResponse].success(data)


@admin_router.get("", summary="分页查询实验室列表")
async def list_labs(
    query: Annotated[LabListQuery, Depends()],
    service: Annotated[LabService, Depends(get_lab_service)],
) -> ApiResponse[PageResult[LabListItemResponse]]:
    """管理端分页查询全状态实验室列表"""
    data = await service.list_labs(query, exclude_disabled=False)
    return ApiResponse.success(data)


@admin_router.post("", summary="新增实验室")
async def create_lab(
    request: LabUpsertRequest,
    service: Annotated[LabService, Depends(get_lab_service)],
) -> ApiResponse[CreatedIdResponse]:
    """管理端新增实验室"""
    data = await service.create_lab(request)
    return ApiResponse.success(data)


@admin_router.patch("/batch/status", summary="批量修改实验室状态")
async def batch_update_lab_status(
    request: BatchUpdateLabStatusRequest,
    service: Annotated[LabService, Depends(get_lab_service)],
) -> ApiResponse[BatchAffectedResponse]:
    """管理端批量修改实验室状态"""
    data = await service.update_status_by_ids(request.ids, request.status)
    return ApiResponse.success(data)


@admin_router.post("/batch/delete", summary="批量删除实验室")
async def batch_delete_labs(
    request: BatchLabIdsRequest,
    service: Annotated[LabService, Depends(get_lab_service)],
) -> ApiResponse[BatchAffectedResponse]:
    """管理端批量删除实验室"""
    data = await service.delete_by_ids(request.ids)
    return ApiResponse.success(data)


@admin_router.get("/{lab_id}", summary="获取实验室详情")
async def get_lab(
    lab_id: Annotated[int, Path(ge=1)],
    service: Annotated[LabService, Depends(get_lab_service)],
) -> ApiResponse[LabManageDetailResponse]:
    """管理端获取实验室详情 (含 cover_key 回显)"""
    data = await service.get_lab(lab_id, exclude_disabled=False)
    return ApiResponse.success(data)


@admin_router.put("/{lab_id}", summary="更新实验室信息")
async def update_lab(
    lab_id: Annotated[int, Path(ge=1)],
    request: LabUpsertRequest,
    service: Annotated[LabService, Depends(get_lab_service)],
) -> ApiResponse[None]:
    """管理端全量更新实验室基础信息"""
    await service.update_lab(lab_id, request)
    return ApiResponse.success()


@admin_router.patch("/{lab_id}/status", summary="修改实验室状态")
async def update_lab_status(
    lab_id: Annotated[int, Path(ge=1)],
    request: UpdateLabStatusRequest,
    service: Annotated[LabService, Depends(get_lab_service)],
) -> ApiResponse[None]:
    """管理端修改单个实验室状态 (复用批量实现)"""
    await service.update_status_by_ids([lab_id], request.status)
    return ApiResponse.success()


@admin_router.delete("/{lab_id}", summary="删除实验室")
async def delete_lab(
    lab_id: Annotated[int, Path(ge=1)],
    service: Annotated[LabService, Depends(get_lab_service)],
) -> ApiResponse[None]:
    """管理端删除单个实验室 (复用批量实现)"""
    await service.delete_by_ids([lab_id])
    return ApiResponse.success()


@admin_router.put("/{lab_id}/open-hours", summary="配置实验室开放时间")
async def replace_lab_open_hours(
    lab_id: Annotated[int, Path(ge=1)],
    request: ReplaceLabOpenHoursRequest,
    service: Annotated[LabService, Depends(get_lab_service)],
) -> ApiResponse[None]:
    """管理端全量替换实验室周开放时间规则"""
    await service.replace_open_hours(lab_id, request)
    return ApiResponse.success()
