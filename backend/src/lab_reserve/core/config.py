from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

BASE_DIR = Path(__file__).resolve().parents[3]


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=BASE_DIR / ".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # App
    APP_NAME: str = "lab-reserve"
    APP_ENV: Literal["development", "production", "test"] = "development"
    DEBUG: bool = True

    # CORS
    CORS_ORIGINS: list[str] = [
        "http://localhost:5173",
        "http://127.0.0.1:5173",
    ]

    # Database
    DATABASE_URL: str = f"sqlite+aiosqlite:///{(BASE_DIR / 'lab_reserve.db').as_posix()}"
    DATABASE_ECHO: bool = False

    # JWT
    JWT_SECRET_KEY: str = ""
    JWT_ALGORITHM: str = "HS256"
    JWT_ACCESS_EXPIRE_MINUTES: int = 30
    JWT_REFRESH_EXPIRE_DAYS: int = 7

    # LLM (OpenAI-compatible)
    LLM_BASE_URL: str = "https://api.openai.com/v1"
    LLM_API_KEY: str = ""
    LLM_MODEL: str = "gpt-4o-mini"

    # Logging
    LOG_LEVEL: str = "INFO"
    LOG_DIR: str = "logs"
    LOG_MAX_BYTES: int = 10 * 1024 * 1024
    LOG_BACKUP_COUNT: int = 5

    # Storage
    STORAGE_LOCAL_DIR: str = "uploads"
    STORAGE_URL_PREFIX: str = "/uploads"
    STORAGE_PUBLIC_BASE_URL: str = "/uploads"
    STORAGE_MAX_FILE_SIZE_MB: int = 10

    # Initial Admin
    INIT_ADMIN_USERNAME: str = "admin"
    INIT_ADMIN_PASSWORD: str = ""

    @field_validator("JWT_SECRET_KEY")
    @classmethod
    def _validate_jwt_secret_key(cls, value: str) -> str:
        stripped = value.strip()
        if not stripped:
            raise ValueError("JWT_SECRET_KEY 不能为空, 请在 .env 或环境变量中配置")
        if len(stripped.encode("utf-8")) < 32:
            raise ValueError("JWT_SECRET_KEY 长度不能少于 32 字节")
        return stripped


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
