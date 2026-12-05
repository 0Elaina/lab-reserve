import logging
import re
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, datetime
from enum import Enum, StrEnum
from pathlib import Path
from typing import Self

import uuid_utils
from fastapi import UploadFile

from lab_reserve.core.config import settings

logger = logging.getLogger(__name__)

CHUNK_SIZE = 64 * 1024
_SUBDIR_PATTERN = re.compile(r"^[a-z0-9][a-z0-9_-]{0,31}$")


class FileCategory(StrEnum):
    IMAGE = "image"
    DOCUMENT = "document"


class FileType(Enum):
    JPEG = (
        FileCategory.IMAGE,
        "jpg",
        "image/jpeg",
        frozenset({"jpg", "jpeg"}),
        frozenset({"image/jpeg", "image/jpg"}),
    )
    PNG = (FileCategory.IMAGE, "png", "image/png")
    WEBP = (FileCategory.IMAGE, "webp", "image/webp")
    PDF = (FileCategory.DOCUMENT, "pdf", "application/pdf")
    DOCX = (
        FileCategory.DOCUMENT,
        "docx",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    )
    XLSX = (
        FileCategory.DOCUMENT,
        "xlsx",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    )
    TXT = (FileCategory.DOCUMENT, "txt", "text/plain")

    def __init__(
        self,
        category: FileCategory,
        extension: str,
        mime_type: str,
        allowed_extensions: frozenset[str] | None = None,
        allowed_mime_types: frozenset[str] | None = None,
    ) -> None:
        # 初始化规范主值 未单独传允许集合时默认仅匹配主值
        self.category = category
        self.extension = extension
        self.mime_type = mime_type
        self.allowed_extensions = (
            allowed_extensions if allowed_extensions is not None else frozenset({extension})
        )
        self.allowed_mime_types = (
            allowed_mime_types if allowed_mime_types is not None else frozenset({mime_type})
        )

    def matches(self, extension: str, mime_type: str) -> bool:
        # 扩展名与 MIME 类型需同时命中当前文件类型定义
        return extension in self.allowed_extensions and mime_type in self.allowed_mime_types

    @classmethod
    def by_category(cls, category: FileCategory) -> tuple[Self, ...]:
        return tuple(member for member in cls if member.category is category)


class FileStorageError(Exception):
    def __init__(self, code: str, message: str) -> None:
        self.code = code
        self.message = message
        super().__init__(message)


@dataclass(frozen=True, slots=True)
class StoredFile:
    key: str
    url: str
    file_type: FileType
    extension: str
    mime_type: str
    size: int


class LocalFileStorage:
    def __init__(self, base_dir: Path, url_prefix: str, default_max_size: int) -> None:
        self.base_dir = base_dir.resolve()
        self.url_prefix = "/" + url_prefix.strip("/")
        self.default_max_size = default_max_size

    def ensure_dir(self) -> Path:
        # 确保本地上传根目录存在
        self.base_dir.mkdir(parents=True, exist_ok=True)
        return self.base_dir

    def build_url(self, key: str) -> str:
        clean_key = key.lstrip("/")
        return f"{self.url_prefix}/{clean_key}"

    def _normalize_key(self, key_or_url: str) -> str:
        # 去除访问路径前缀与多余斜杠 统一得到相对存储键
        value = key_or_url.strip().replace("\\", "/")
        prefix = f"{self.url_prefix}/"
        if value.startswith(prefix):
            value = value[len(prefix) :]
        return value.lstrip("/")

    def resolve_path(self, key_or_url: str) -> Path:
        # 将相对键或访问 URL 解析为本地安全路径
        key = self._normalize_key(key_or_url)
        if not key:
            logger.warning("解析文件路径失败 路径为空")
            raise FileStorageError("INVALID_FILE_PATH", "文件路径无效")

        # 校验真实路径必须位于上传根目录之内 防止路径穿越
        candidate = (self.base_dir / key).resolve()
        if candidate == self.base_dir or not candidate.is_relative_to(self.base_dir):
            logger.warning("拦截非法文件路径访问 key=%s", key_or_url)
            raise FileStorageError("INVALID_FILE_PATH", "非法的文件路径")
        return candidate

    async def save(
        self,
        file: UploadFile,
        *,
        category: FileCategory = FileCategory.IMAGE,
        allowed_types: Iterable[FileType] | None = None,
        subdir: str = "common",
        max_size: int | None = None,
    ) -> StoredFile:
        # 校验目录、文件类型与大小后按块流式落盘并返回归一化元信息
        if not _SUBDIR_PATTERN.match(subdir):
            logger.warning("拒绝非法存储子目录 subdir=%s", subdir)
            raise FileStorageError("INVALID_FILE_SUBDIR", "文件目录名称不合法")

        # 未显式指定具体类型列表时按大类枚举筛选允许的 FileType
        candidate_types = (
            tuple(allowed_types)
            if allowed_types is not None
            else FileType.by_category(category)
        )
        ext = Path(file.filename or "").suffix.lower().lstrip(".")
        mime_type = (file.content_type or "").lower()

        matched_type = next(
            (ft for ft in candidate_types if ft.matches(ext, mime_type)),
            None,
        )
        if matched_type is None:
            logger.warning(
                "拒绝不支持或类型不匹配的文件 filename=%s ext=%s mime=%s",
                file.filename,
                ext,
                mime_type,
            )
            raise FileStorageError("INVALID_FILE_TYPE", "不支持的文件类型或格式不匹配")

        # 落盘统一归一化为命中的规范扩展名与规范 MIME 类型
        canonical_ext = matched_type.extension
        canonical_mime = matched_type.mime_type

        size_limit = max_size if max_size is not None else self.default_max_size
        now = datetime.now(UTC)
        relative_path = (
            Path(subdir) / f"{now:%Y}" / f"{now:%m}" / f"{uuid_utils.uuid7()}.{canonical_ext}"
        )
        target_path = (self.base_dir / relative_path).resolve()
        target_path.parent.mkdir(parents=True, exist_ok=True)

        total_size = 0
        try:
            # 按块流式写入并在超限时立即中断 避免大文件占满内存
            with target_path.open("wb") as buffer:
                while chunk := await file.read(CHUNK_SIZE):
                    total_size += len(chunk)
                    if total_size > size_limit:
                        logger.warning(
                            "上传文件超出大小限制 filename=%s size=%s limit=%s",
                            file.filename,
                            total_size,
                            size_limit,
                        )
                        raise FileStorageError("FILE_TOO_LARGE", "文件大小超出限制")
                    buffer.write(chunk)

            if total_size == 0:
                logger.warning("拒绝空文件上传 filename=%s", file.filename)
                raise FileStorageError("EMPTY_FILE", "上传文件不能为空")
        except Exception:
            # 写入异常或校验失败时清理残留文件
            target_path.unlink(missing_ok=True)
            raise
        finally:
            await file.close()

        key = relative_path.as_posix()
        logger.info(
            "文件保存成功 key=%s type=%s mime=%s size=%s",
            key,
            matched_type.name,
            canonical_mime,
            total_size,
        )
        return StoredFile(
            key=key,
            url=self.build_url(key),
            file_type=matched_type,
            extension=canonical_ext,
            mime_type=canonical_mime,
            size=total_size,
        )

    def delete(self, key_or_url: str) -> bool:
        # 安全删除已上传文件 目标不存在时幂等返回 False
        target_path = self.resolve_path(key_or_url)
        if not target_path.is_file():
            logger.info("待删除文件不存在 已跳过 key=%s", key_or_url)
            return False
        target_path.unlink()
        logger.info("文件删除成功 key=%s", key_or_url)
        return True


file_storage = LocalFileStorage(
    base_dir=settings.resolved_upload_dir,
    url_prefix=settings.upload_url_prefix,
    default_max_size=settings.upload_max_size,
)
