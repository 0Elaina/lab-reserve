from typing import Annotated

from fastapi import APIRouter, Depends, Path, Query, status

from lab_reserve.common.auth.dependencies import require_admin
from lab_reserve.common.auth.enums import AccountType
from lab_reserve.common.auth.principal import AuthPrincipal
from lab_reserve.common.web.pagination import PageQuery, PageResult
from lab_reserve.common.web.response import ApiResponse
from lab_reserve.modules.user.dependencies import get_account_service
from lab_reserve.modules.user.enums import AccountStatus
from lab_reserve.modules.user.schemas.account import (
    AccountResponse,
    BatchUpdateAccountStatusRequest,
    BatchUpdateAccountStatusResponse,
    CreateAccountRequest,
    UpdateAccountStatusRequest,
)
from lab_reserve.modules.user.services.account_service import AccountService

admin_account_router = APIRouter(prefix="/admin/accounts", tags=["管理端账号接口"])


@admin_account_router.get(
    "",
    summary="分页查询账号列表",
    response_model=ApiResponse[PageResult[AccountResponse]],
)
async def list_accounts(
    page_query: Annotated[PageQuery, Query()],
    _principal: Annotated[AuthPrincipal, Depends(require_admin)],
    account_service: Annotated[AccountService, Depends(get_account_service)],
    keyword: str | None = None,
    account_type: AccountType | None = None,
    account_status: Annotated[AccountStatus | None, Query(alias="status")] = None,
) -> ApiResponse[PageResult[AccountResponse]]:
    # 按关键词、账号类型与状态条件分页返回账号列表
    page = await account_service.list_accounts(
        page_query,
        keyword=keyword,
        account_type=account_type,
        status=account_status,
    )
    return ApiResponse.success(page)


@admin_account_router.post(
    "",
    summary="后台创建账号",
    status_code=status.HTTP_201_CREATED,
    response_model=ApiResponse[AccountResponse],
)
async def create_account(
    payload: CreateAccountRequest,
    principal: Annotated[AuthPrincipal, Depends(require_admin)],
    account_service: Annotated[AccountService, Depends(get_account_service)],
) -> ApiResponse[AccountResponse]:
    account = await account_service.create_account(principal.account_id, payload)
    return ApiResponse.success(account)


@admin_account_router.patch(
    "/batch/status",
    summary="批量更新账号状态",
    response_model=ApiResponse[BatchUpdateAccountStatusResponse],
)
async def batch_update_account_status(
    payload: BatchUpdateAccountStatusRequest,
    principal: Annotated[AuthPrincipal, Depends(require_admin)],
    account_service: Annotated[AccountService, Depends(get_account_service)],
) -> ApiResponse[BatchUpdateAccountStatusResponse]:
    affected = await account_service.update_accounts_status(
        principal.account_id,
        payload.account_ids,
        payload.status,
    )
    return ApiResponse.success(BatchUpdateAccountStatusResponse.of(affected))


@admin_account_router.get(
    "/{account_id}",
    summary="获取账号详情",
    response_model=ApiResponse[AccountResponse],
)
async def get_account_detail(
    account_id: Annotated[int, Path(ge=1)],
    _principal: Annotated[AuthPrincipal, Depends(require_admin)],
    account_service: Annotated[AccountService, Depends(get_account_service)],
) -> ApiResponse[AccountResponse]:
    account = await account_service.get_account(account_id)
    return ApiResponse.success(account)


@admin_account_router.patch(
    "/{account_id}/status",
    summary="更新账号状态",
    response_model=ApiResponse[AccountResponse],
)
async def update_account_status(
    account_id: Annotated[int, Path(ge=1)],
    payload: UpdateAccountStatusRequest,
    principal: Annotated[AuthPrincipal, Depends(require_admin)],
    account_service: Annotated[AccountService, Depends(get_account_service)],
) -> ApiResponse[AccountResponse]:
    # 复用统一批量状态更新方法并在更新后读取最新账号详情
    await account_service.update_accounts_status(
        principal.account_id,
        [account_id],
        payload.status,
    )
    account = await account_service.get_account(account_id)
    return ApiResponse.success(account)
