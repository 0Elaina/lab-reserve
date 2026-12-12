from typing import Annotated

from fastapi import APIRouter, Depends, Path

from lab_reserve.common.pagination import PageResult
from lab_reserve.common.response import ApiResponse
from lab_reserve.core.auth import AuthContext, get_auth_context, require_admin
from lab_reserve.modules.user.dependencies import get_user_profile_service, get_user_service
from lab_reserve.modules.user.schemas import (
    ResetUserPasswordRequest,
    UpdateAvatarRequest,
    UpdateProfileRequest,
    UpdateUserStatusRequest,
    UserListQuery,
    UserProfileResponse,
)
from lab_reserve.modules.user.services.profile_service import UserProfileService
from lab_reserve.modules.user.services.user_service import UserService

router = APIRouter(prefix="/users", tags=["用户个人接口"])
admin_router = APIRouter(
    prefix="/admin/users",
    tags=["管理端用户接口"],
    dependencies=[Depends(require_admin)],
)


@router.get("/me", summary="获取当前账号资料")
async def get_me(
    auth: Annotated[AuthContext, Depends(get_auth_context)],
    service: Annotated[UserProfileService, Depends(get_user_profile_service)],
) -> ApiResponse[UserProfileResponse]:
    data = await service.get_me(auth.account_id)
    return ApiResponse.success(data)


@router.put("/me", summary="更新当前账号资料")
async def update_me(
    request: UpdateProfileRequest,
    auth: Annotated[AuthContext, Depends(get_auth_context)],
    service: Annotated[UserProfileService, Depends(get_user_profile_service)],
) -> ApiResponse[None]:
    await service.update_me(auth.account_id, request)
    return ApiResponse.success()


@router.put("/me/avatar", summary="更新当前账号头像")
async def update_avatar(
    request: UpdateAvatarRequest,
    auth: Annotated[AuthContext, Depends(get_auth_context)],
    service: Annotated[UserProfileService, Depends(get_user_profile_service)],
) -> ApiResponse[None]:
    await service.update_avatar(auth.account_id, request)
    return ApiResponse.success()


@admin_router.get("", summary="分页查询用户列表")
async def list_users(
    query: Annotated[UserListQuery, Depends()],
    service: Annotated[UserService, Depends(get_user_service)],
) -> ApiResponse[PageResult[UserProfileResponse]]:
    data = await service.list_users(query)
    return ApiResponse.success(data)


@admin_router.get("/{user_id}", summary="获取用户详情")
async def get_user(
    user_id: Annotated[int, Path(ge=1)],
    service: Annotated[UserService, Depends(get_user_service)],
) -> ApiResponse[UserProfileResponse]:
    data = await service.get_user(user_id)
    return ApiResponse.success(data)


@admin_router.patch("/{user_id}/status", summary="启用或禁用普通用户")
async def update_user_status(
    user_id: Annotated[int, Path(ge=1)],
    request: UpdateUserStatusRequest,
    service: Annotated[UserService, Depends(get_user_service)],
) -> ApiResponse[None]:
    await service.update_status(user_id, request)
    return ApiResponse.success()


@admin_router.put("/{user_id}/password", summary="重置普通用户密码")
async def reset_user_password(
    user_id: Annotated[int, Path(ge=1)],
    request: ResetUserPasswordRequest,
    service: Annotated[UserService, Depends(get_user_service)],
) -> ApiResponse[None]:
    await service.reset_password(user_id, request)
    return ApiResponse.success()
