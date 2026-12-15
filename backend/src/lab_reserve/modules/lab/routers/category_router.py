from typing import Annotated

from fastapi import APIRouter, Depends, Path

from lab_reserve.common.response import ApiResponse
from lab_reserve.common.schemas import CreatedIdResponse
from lab_reserve.core.auth import require_admin
from lab_reserve.modules.lab.dependencies import get_lab_category_service
from lab_reserve.modules.lab.schemas.category_schemas import (
    LabCategoryRequest,
    LabCategoryResponse,
    LabCategoryWithCountResponse,
)
from lab_reserve.modules.lab.services.category_service import LabCategoryService

router = APIRouter(prefix="/lab-categories", tags=["实验室分类接口"])
admin_router = APIRouter(
    prefix="/admin/lab-categories",
    tags=["管理端实验室分类接口"],
    dependencies=[Depends(require_admin)],
)


@router.get("", summary="获取实验室分类列表")
async def list_categories(
    service: Annotated[LabCategoryService, Depends(get_lab_category_service)],
) -> ApiResponse[list[LabCategoryResponse]]:
    data = await service.list_categories()
    return ApiResponse.success(data)


@admin_router.get("", summary="获取实验室分类列表")
async def list_categories_with_count(
    service: Annotated[LabCategoryService, Depends(get_lab_category_service)],
) -> ApiResponse[list[LabCategoryWithCountResponse]]:
    data = await service.list_categories_with_count()
    return ApiResponse.success(data)


@admin_router.post("", summary="新增实验室分类")
async def create_category(
    request: LabCategoryRequest,
    service: Annotated[LabCategoryService, Depends(get_lab_category_service)],
) -> ApiResponse[CreatedIdResponse]:
    data = await service.create_category(request)
    return ApiResponse.success(data)


@admin_router.put("/{category_id}", summary="更新实验室分类")
async def update_category(
    category_id: Annotated[int, Path(ge=1)],
    request: LabCategoryRequest,
    service: Annotated[LabCategoryService, Depends(get_lab_category_service)],
) -> ApiResponse[None]:
    await service.update_category(category_id, request)
    return ApiResponse.success()


@admin_router.delete("/{category_id}", summary="删除实验室分类")
async def delete_category(
    category_id: Annotated[int, Path(ge=1)],
    service: Annotated[LabCategoryService, Depends(get_lab_category_service)],
) -> ApiResponse[None]:
    await service.delete_category(category_id)
    return ApiResponse.success()
