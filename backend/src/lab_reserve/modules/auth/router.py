from typing import Annotated

from fastapi import APIRouter, Depends

from lab_reserve.common.enums import AccountType
from lab_reserve.common.response import ApiResponse
from lab_reserve.core.auth import AuthContext, get_auth_context, require_admin
from lab_reserve.modules.auth.dependencies import get_auth_service
from lab_reserve.modules.auth.schemas import (
    AuthResponse,
    ChangePasswordRequest,
    LoginRequest,
    RefreshTokenRequest,
    RegisterRequest,
)
from lab_reserve.modules.auth.services.service import AuthService

router = APIRouter(prefix="/auth", tags=["用户认证接口"])
admin_router = APIRouter(prefix="/admin/auth", tags=["管理员认证接口"])


@router.post("/register", summary="用户注册")
async def register(
    request: RegisterRequest, auth_service: Annotated[AuthService, Depends(get_auth_service)]
) -> ApiResponse[AuthResponse]:

    data = await auth_service.register(request)
    return ApiResponse.success(data)


@router.post("/login", summary="用户登录")
async def login(
    request: LoginRequest, auth_service: Annotated[AuthService, Depends(get_auth_service)]
) -> ApiResponse[AuthResponse]:

    data = await auth_service.login(request, account_type=AccountType.USER)
    return ApiResponse.success(data)


@router.post("/refresh", summary="刷新访问令牌")
async def refresh(
    request: RefreshTokenRequest, auth_service: Annotated[AuthService, Depends(get_auth_service)]
) -> ApiResponse[AuthResponse]:

    data = await auth_service.refresh(request, account_type=AccountType.USER)
    return ApiResponse.success(data)


@router.post("/logout", summary="退出登录")
async def logout(
    request: RefreshTokenRequest, auth_service: Annotated[AuthService, Depends(get_auth_service)]
) -> ApiResponse[None]:

    await auth_service.logout(request, account_type=AccountType.USER)
    return ApiResponse.success()


@router.put("/password", summary="修改密码")
async def change_password(
    request: ChangePasswordRequest,
    auth: Annotated[AuthContext, Depends(get_auth_context)],
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> ApiResponse[None]:
    await auth_service.change_password(auth.account_id, request, account_type=AccountType.USER)
    return ApiResponse.success()


@admin_router.post("/login", summary="管理端登录")
async def admin_login(
    request: LoginRequest, auth_service: Annotated[AuthService, Depends(get_auth_service)]
) -> ApiResponse[AuthResponse]:

    data = await auth_service.login(request, account_type=AccountType.ADMIN)
    return ApiResponse.success(data)


@admin_router.post("/refresh", summary="刷新管理端访问令牌")
async def admin_refresh(
    request: RefreshTokenRequest, auth_service: Annotated[AuthService, Depends(get_auth_service)]
) -> ApiResponse[AuthResponse]:

    data = await auth_service.refresh(request, account_type=AccountType.ADMIN)
    return ApiResponse.success(data)


@admin_router.post("/logout", summary="管理端退出登录")
async def admin_logout(
    request: RefreshTokenRequest, auth_service: Annotated[AuthService, Depends(get_auth_service)]
) -> ApiResponse[None]:

    await auth_service.logout(request, account_type=AccountType.ADMIN)
    return ApiResponse.success()


@admin_router.put("/password", summary="管理端修改密码")
async def admin_change_password(
    request: ChangePasswordRequest,
    auth: Annotated[AuthContext, Depends(require_admin)],
    auth_service: Annotated[AuthService, Depends(get_auth_service)],
) -> ApiResponse[None]:
    await auth_service.change_password(auth.account_id, request, account_type=AccountType.ADMIN)
    return ApiResponse.success()
