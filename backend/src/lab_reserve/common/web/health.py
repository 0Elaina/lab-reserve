from typing import Annotated

from fastapi import APIRouter, Depends
from sqlalchemy import text
from sqlalchemy.ext.asyncio import AsyncSession

from lab_reserve.common.web.response import ApiResponse
from lab_reserve.core.database import get_db_session

health_router = APIRouter(tags=["系统"])


@health_router.get(
    "/health",
    summary="健康检查",
    response_model=ApiResponse[dict[str, str]],
)
async def health_check(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> ApiResponse[dict[str, str]]:
    # 执行轻量探活查询验证数据库连通性
    await session.execute(text("SELECT 1"))
    return ApiResponse.success({"status": "ok", "database": "ok"})
