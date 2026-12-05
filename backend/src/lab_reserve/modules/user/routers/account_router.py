from typing import Annotated

from fastapi import APIRouter, Depends, Response, UploadFile

from lab_reserve.common.auth.dependencies import get_current_principal
from lab_reserve.common.auth.principal import AuthPrincipal
from lab_reserve.common.web.response import ApiResponse
from lab_reserve.modules.user.dependencies import get_account_service
from lab_reserve.modules.user.schemas.account import (
    AccountResponse,
    ChangePasswordRequest,
    UpdateAccountProfileRequest,
)
from lab_reserve.modules.user.services.account_service import AccountService
from lab_reserve.modules.user.utils.auth_cookie import clear_refresh_cookie

account_router = APIRouter(prefix="/accounts", tags=["个人账号接口"])


@account_router.get(
    "/me",
    summary="获取当前账号信息",
    response_model=ApiResponse[AccountResponse],
)
async def get_my_account(
    principal: Annotated[AuthPrincipal, Depends(get_current_principal)],
    account_service: Annotated[AccountService, Depends(get_account_service)],
) -> ApiResponse[AccountResponse]:
    account = await account_service.get_profile(principal.account_id)
    return ApiResponse.success(account)


@account_router.patch(
    "/me",
    summary="更新个人资料",
    response_model=ApiResponse[AccountResponse],
)
async def update_my_profile(
    payload: UpdateAccountProfileRequest,
    principal: Annotated[AuthPrincipal, Depends(get_current_principal)],
    account_service: Annotated[AccountService, Depends(get_account_service)],
) -> ApiResponse[AccountResponse]:
    account = await account_service.update_profile(principal.account_id, payload)
    return ApiResponse.success(account)


@account_router.put(
    "/me/avatar",
    summary="上传更换头像",
    response_model=ApiResponse[AccountResponse],
)
async def update_my_avatar(
    file: UploadFile,
    principal: Annotated[AuthPrincipal, Depends(get_current_principal)],
    account_service: Annotated[AccountService, Depends(get_account_service)],
) -> ApiResponse[AccountResponse]:
    account = await account_service.update_avatar(principal.account_id, file)
    return ApiResponse.success(account)


@account_router.put(
    "/me/password",
    summary="修改账号密码",
    response_model=ApiResponse[None],
)
async def change_my_password(
    payload: ChangePasswordRequest,
    response: Response,
    principal: Annotated[AuthPrincipal, Depends(get_current_principal)],
    account_service: Annotated[AccountService, Depends(get_account_service)],
) -> ApiResponse[None]:
    # 修改密码成功后同步清除对应端的刷新令牌 Cookie 要求重新登录
    await account_service.change_password(principal.account_id, payload)
    clear_refresh_cookie(response, principal.account_type)
    return ApiResponse.success(None)
