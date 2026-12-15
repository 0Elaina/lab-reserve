from fastapi import APIRouter

from lab_reserve.modules.analytics.router import admin_router as admin_analytics_router
from lab_reserve.modules.auth.router import admin_router as admin_auth_router
from lab_reserve.modules.auth.router import router as auth_router
from lab_reserve.modules.files.router import router as files_router
from lab_reserve.modules.lab.routers.category_router import (
    admin_router as admin_lab_category_router,
)
from lab_reserve.modules.lab.routers.category_router import router as lab_category_router
from lab_reserve.modules.lab.routers.lab_router import admin_router as admin_lab_router
from lab_reserve.modules.lab.routers.lab_router import router as lab_router
from lab_reserve.modules.reservation.routers.reservation_review_router import (
    admin_router as admin_reservation_router,
)
from lab_reserve.modules.reservation.routers.reservation_router import (
    availability_router as lab_availability_router,
)
from lab_reserve.modules.reservation.routers.reservation_router import (
    router as reservation_router,
)
from lab_reserve.modules.user.router import admin_router as admin_user_router
from lab_reserve.modules.user.router import router as user_router

api_v1_router = APIRouter(prefix="/api/v1")

api_v1_router.include_router(auth_router)
api_v1_router.include_router(admin_auth_router)

api_v1_router.include_router(files_router)
api_v1_router.include_router(user_router)
api_v1_router.include_router(admin_user_router)
api_v1_router.include_router(lab_category_router)
api_v1_router.include_router(admin_lab_category_router)
api_v1_router.include_router(lab_router)
api_v1_router.include_router(lab_availability_router)
api_v1_router.include_router(admin_lab_router)
api_v1_router.include_router(reservation_router)
api_v1_router.include_router(admin_reservation_router)
api_v1_router.include_router(admin_analytics_router)
