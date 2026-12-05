from typing import Annotated

from fastapi import APIRouter, Depends, Request, Response, status

from lab_reserve.common.auth.enums import AccountType
from lab_reserve.common.web.response import ApiResponse
from lab_reserve.modules.user.dependencies import get_auth_service
from lab_reserve.modules.user.schemas.auth import (
    LoginRequest,
    LoginResponse,
    RegisterRequest,
)
from lab_reserve.modules.user.services.auth_service import AuthService
from lab_reserve.modules.user.utils.auth_cookie import (
    clear_refresh_cookie,
    get_refresh_cookie,
    set_refresh_cookie,
)

auth_router = APIRouter(prefix="/auth", tags=["用户认证接口"])


@auth_router.post(
    "/register",
    summary="用户注册",
    status_code=status.HTTP_201_CREATED,
    response_model=ApiResponse[LoginResponse],
)
async def register(
    payload: RegisterRequest,
    response: Response,
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> ApiResponse[LoginResponse]:
    # 注册用户端账号并下发刷新令牌 Cookie 与登录响应
    issued = await auth_service.register(payload)
    set_refresh_cookie(response, issued.refresh_token, AccountType.USER)
    return ApiResponse.success(
        LoginResponse.of(access_token=issued.access_token, expires_in=issued.expires_in)
    )


@auth_router.post(
    "/login",
    summary="用户登录",
    response_model=ApiResponse[LoginResponse],
)
async def login(
    payload: LoginRequest,
    response: Response,
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> ApiResponse[LoginResponse]:
    # 校验用户端凭证后下发刷新令牌 Cookie 与登录响应
    issued = await auth_service.login(payload, expected_account_type=AccountType.USER)
    set_refresh_cookie(response, issued.refresh_token, AccountType.USER)
    return ApiResponse.success(
        LoginResponse.of(access_token=issued.access_token, expires_in=issued.expires_in)
    )


@auth_router.post(
    "/refresh",
    summary="刷新访问令牌",
    response_model=ApiResponse[LoginResponse],
)
async def refresh_token(
    request: Request,
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> ApiResponse[LoginResponse]:
    # 读取用户端刷新令牌 Cookie 并换发新的访问令牌
    token_from_cookie = get_refresh_cookie(request, AccountType.USER)
    login_response = await auth_service.refresh(
        token_from_cookie,
        expected_account_type=AccountType.USER,
    )
    return ApiResponse.success(login_response)


@auth_router.post(
    "/logout",
    summary="退出登录",
    response_model=ApiResponse[None],
)
async def logout(
    request: Request,
    response: Response,
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> ApiResponse[None]:
    # 撤销当前认证会话并清除用户端刷新令牌 Cookie
    token_from_cookie = get_refresh_cookie(request, AccountType.USER)
    await auth_service.logout(token_from_cookie)
    clear_refresh_cookie(response, AccountType.USER)
    return ApiResponse.success(None)
