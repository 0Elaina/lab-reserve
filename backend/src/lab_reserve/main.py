from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi_pagination import add_pagination

from lab_reserve.api.v1.router import api_v1_router
from lab_reserve.common.exception_handlers import register_exception_handlers
from lab_reserve.common.response import ApiResponse
from lab_reserve.core.config import settings
from lab_reserve.core.database import engine
from lab_reserve.core.logging import setup_logging
from lab_reserve.core.storage.service import resolve_local_storage_dir
from lab_reserve.middleware.request_context import REQUEST_ID_HEADER, RequestContextMiddleware


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    yield
    await engine.dispose()


def create_app() -> FastAPI:
    setup_logging()

    app = FastAPI(
        title=settings.APP_NAME,
        debug=settings.DEBUG,
        lifespan=lifespan,
        docs_url="/docs" if settings.DEBUG else None,
        redoc_url="/redoc" if settings.DEBUG else None,
        openapi_url="/openapi.json" if settings.DEBUG else None,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.CORS_ORIGINS,
        allow_credentials=False,
        allow_methods=["*"],
        allow_headers=["*"],
        expose_headers=[REQUEST_ID_HEADER],
    )
    app.add_middleware(RequestContextMiddleware)

    register_exception_handlers(app)
    add_pagination(app)
    app.mount(
        settings.STORAGE_URL_PREFIX,
        StaticFiles(directory=resolve_local_storage_dir()),
        name="uploads",
    )
    app.include_router(api_v1_router, prefix=settings.API_V1_PREFIX)

    @app.get("/health", response_model=ApiResponse[dict[str, str]], tags=["system"])
    async def health_check() -> ApiResponse[dict[str, str]]:
        return ApiResponse.success({"status": "ok"})

    return app


app = create_app()
