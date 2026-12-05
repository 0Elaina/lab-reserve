from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response

from lab_reserve.common.auth.enums import AccountType
from lab_reserve.common.web.response import ApiResponse
from lab_reserve.modules.user.dependencies import get_auth_service
from lab_reserve.modules.user.schemas.auth import LoginRequest, LoginResponse
from lab_reserve.modules.user.services.auth_service import AuthService
from lab_reserve.modules.user.utils.auth_cookie import (
    clear_refresh_cookie,
    get_refresh_cookie,
    set_refresh_cookie,
)

admin_auth_router = APIRouter(prefix="/admin/auth", tags=["管理端认证接口"])


@admin_auth_router.post(
    "/login",
    summary="管理员登录",
    response_model=ApiResponse[LoginResponse],
)
async def admin_login(
    payload: LoginRequest,
    response: Response,
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> ApiResponse[LoginResponse]:
    # 校验管理端凭证后下发管理端刷新令牌 Cookie 与登录响应
    issued = await auth_service.login(payload, expected_account_type=AccountType.ADMIN)
    set_refresh_cookie(response, issued.refresh_token, AccountType.ADMIN)
    return ApiResponse.success(
        LoginResponse.of(access_token=issued.access_token, expires_in=issued.expires_in)
    )


@admin_auth_router.post(
    "/refresh",
    summary="刷新管理端访问令牌",
    response_model=ApiResponse[LoginResponse],
)
async def admin_refresh_token(
    request: Request,
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> ApiResponse[LoginResponse]:
    # 读取管理端刷新令牌 Cookie 并换发新的访问令牌
    token_from_cookie = get_refresh_cookie(request, AccountType.ADMIN)
    login_response = await auth_service.refresh(
        token_from_cookie,
        expected_account_type=AccountType.ADMIN,
    )
    return ApiResponse.success(login_response)


@admin_auth_router.post(
    "/logout",
    summary="管理员退出登录",
    response_model=ApiResponse[None],
)
async def admin_logout(
    request: Request,
    response: Response,
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> ApiResponse[None]:
    # 撤销当前管理端认证会话并清除管理端刷新令牌 Cookie
    token_from_cookie = get_refresh_cookie(request, AccountType.ADMIN)
    await auth_service.logout(token_from_cookie)
    clear_refresh_cookie(response, AccountType.ADMIN)
    return ApiResponse.success(None)
