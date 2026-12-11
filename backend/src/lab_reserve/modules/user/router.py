from typing import Annotated

from fastapi import APIRouter, Depends

from lab_reserve.common.response import ApiResponse
from lab_reserve.core.auth import AuthContext, get_auth_context
from lab_reserve.modules.user.dependencies import get_user_profile_service
from lab_reserve.modules.user.schemas import (
    UpdateAvatarRequest,
    UpdateProfileRequest,
    UserProfileResponse,
)
from lab_reserve.modules.user.services.profile_service import UserProfileService

router = APIRouter(prefix="/users", tags=["用户个人接口"])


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
