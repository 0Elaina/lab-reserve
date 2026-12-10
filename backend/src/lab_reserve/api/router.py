from fastapi import APIRouter

from lab_reserve.api.health import router as health_router
from lab_reserve.api.v1.router import api_v1_router

root_router = APIRouter()

root_router.include_router(health_router)
root_router.include_router(api_v1_router)
