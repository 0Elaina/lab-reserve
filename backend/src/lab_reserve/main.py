import logging
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from lab_reserve.common.web.exception import register_exception_handlers
from lab_reserve.core.config import settings
from lab_reserve.core.database import AsyncSessionLocal, engine, ensure_sqlite_directory
from lab_reserve.core.logging import setup_logging
from lab_reserve.core.storage import file_storage
from lab_reserve.modules.user.repos.account_repo import AccountRepo
from lab_reserve.modules.user.repos.auth_session_repo import AuthSessionRepo
from lab_reserve.modules.user.services.auth_service import AuthService
from lab_reserve.router import root_router

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncGenerator[None, None]:
    # 启动前确保数据库目录就绪并幂等初始化首个管理员 退出时释放连接池
    ensure_sqlite_directory()
    async with AsyncSessionLocal() as session:
        auth_service = AuthService(session, AccountRepo(session), AuthSessionRepo(session))
        await auth_service.ensure_initial_admin()
    logger.info("后端服务启动 app=%s env=%s", settings.app_name, settings.app_env)
    yield
    await engine.dispose()
    logger.info("后端服务已停止 app=%s", settings.app_name)


def create_app() -> FastAPI:
    # 创建并装配 FastAPI 应用实例 中间件、异常处理器、静态目录与顶层聚合路由
    setup_logging()

    app = FastAPI(
        title=settings.app_name,
        lifespan=lifespan,
        docs_url="/docs" if settings.is_development else None,
        redoc_url="/redoc" if settings.is_development else None,
        openapi_url="/openapi.json" if settings.is_development else None,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    register_exception_handlers(app)

    file_storage.ensure_dir()
    app.mount(
        file_storage.url_prefix,
        StaticFiles(directory=file_storage.base_dir),
        name="uploads",
    )

    app.include_router(root_router)

    return app


app = create_app()
