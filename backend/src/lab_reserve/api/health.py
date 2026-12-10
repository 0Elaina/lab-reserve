from fastapi import APIRouter

from lab_reserve.common.response import ApiResponse

router = APIRouter(tags=["系统接口"])


@router.get("/health", summary="健康检查")
async def health_check() -> ApiResponse[dict[str, str]]:
    return ApiResponse.success({"status": "ok"})
