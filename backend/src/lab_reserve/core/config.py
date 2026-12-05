from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import make_url

BACKEND_DIR = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BACKEND_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "LabReserve API"
    app_env: Literal["development", "production", "test"] = "development"
    api_v1_prefix: str = "/api/v1"
    cors_origins: list[str] = Field(
        default_factory=lambda: [
            "http://localhost:5173",
            "http://localhost:5174",
        ]
    )

    database_url: str = "sqlite+aiosqlite:///./data/lab_reserve.db"
    database_echo: bool = False

    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"
    log_dir: str = "./logs"
    log_max_bytes: int = 10 * 1024 * 1024
    log_backup_count: int = 5

    upload_dir: str = "./uploads"
    upload_url_prefix: str = "/uploads"
    upload_max_size: int = 5 * 1024 * 1024

    jwt_secret_key: str = "dev-only-change-this-jwt-secret-key-at-least-32-bytes"
    jwt_algorithm: str = "HS256"
    jwt_access_expire_minutes: int = 30
    jwt_refresh_expire_days: int = 14

    refresh_cookie_name: str = "refresh_token"
    refresh_cookie_path: str = "/api/v1/auth"
    admin_refresh_cookie_name: str = "admin_refresh_token"
    admin_refresh_cookie_path: str = "/api/v1/admin/auth"
    refresh_cookie_secure: bool = False
    refresh_cookie_samesite: Literal["lax", "strict", "none"] = "lax"

    init_admin_username: str | None = None
    init_admin_password: str | None = None

    @field_validator("database_url", mode="after")
    @classmethod
    def resolve_relative_sqlite_url(cls, value: str) -> str:
        # 将相对 SQLite 路径锚定到后端根目录 防止不同工作目录建出多份库文件
        url = make_url(value)
        if (
            not url.drivername.startswith("sqlite")
            or not url.database
            or url.database == ":memory:"
        ):
            return value

        db_path = Path(url.database)
        if db_path.is_absolute():
            return value

        resolved_path = (BACKEND_DIR / db_path).resolve()
        return f"{url.drivername}:///{resolved_path.as_posix()}"

    @property
    def is_development(self) -> bool:
        return self.app_env == "development"

    @property
    def sqlite_db_path(self) -> Path | None:
        # 提取本地 SQLite 文件路径 内存库与非 SQLite 连接返回空
        url = make_url(self.database_url)
        if (
            not url.drivername.startswith("sqlite")
            or not url.database
            or url.database == ":memory:"
        ):
            return None
        return Path(url.database)

    @property
    def resolved_log_dir(self) -> Path:
        path = Path(self.log_dir)
        return path if path.is_absolute() else (BACKEND_DIR / path).resolve()

    @property
    def resolved_upload_dir(self) -> Path:
        path = Path(self.upload_dir)
        return path if path.is_absolute() else (BACKEND_DIR / path).resolve()


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
