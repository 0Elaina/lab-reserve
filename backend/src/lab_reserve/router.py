from fastapi import APIRouter

from lab_reserve.common.web.health import health_router
from lab_reserve.core.config import settings
from lab_reserve.modules.user.routers.account_router import account_router
from lab_reserve.modules.user.routers.admin_account_router import admin_account_router
from lab_reserve.modules.user.routers.admin_auth_router import admin_auth_router
from lab_reserve.modules.user.routers.auth_router import auth_router

api_v1_router = APIRouter(prefix=settings.api_v1_prefix)
api_v1_router.include_router(auth_router)
api_v1_router.include_router(admin_auth_router)
api_v1_router.include_router(account_router)
api_v1_router.include_router(admin_account_router)

# 顶层总路由统一组装系统子路由与版本化业务子路由
root_router = APIRouter()
root_router.include_router(health_router)
root_router.include_router(api_v1_router)
