from pathlib import Path

import filetype
import uuid_utils
from fastapi import UploadFile

from lab_reserve.common.api_code import CommonApiCode
from lab_reserve.common.exception import BusinessException
from lab_reserve.common.utils.time_utils import utc_now
from lab_reserve.core.config import BASE_DIR, settings
from lab_reserve.core.storage.base import StorageBackend, StoredFile
from lab_reserve.core.storage.local import LocalStorageBackend
from lab_reserve.core.storage.types import FileCategory, FileType


def resolve_local_storage_dir() -> Path:
    storage_path = Path(settings.STORAGE_LOCAL_DIR)
    if not storage_path.is_absolute():
        storage_path = BASE_DIR / storage_path
    storage_path.mkdir(parents=True, exist_ok=True)
    return storage_path


def _extract_extension(filename: str | None) -> str:
    if not filename:
        raise BusinessException(CommonApiCode.BAD_REQUEST, "文件名不能为空")
    ext = Path(filename).suffix.lower().lstrip(".")
    if not ext:
        raise BusinessException(CommonApiCode.BAD_REQUEST, "文件缺少扩展名")
    return ext


def _normalize_directory(directory: str) -> str:
    parts = [part for part in directory.strip("/").split("/") if part]
    if not parts or any(part in {".", ".."} for part in parts):
        raise BusinessException(CommonApiCode.BAD_REQUEST, "非法的存储目录")
    return "/".join(parts)


async def _read_file(file: UploadFile) -> bytes:
    max_mb = settings.STORAGE_MAX_FILE_SIZE_MB
    max_size_bytes = max_mb * 1024 * 1024
    data = await file.read(max_size_bytes + 1)
    if not data:
        raise BusinessException(CommonApiCode.BAD_REQUEST, "上传的文件不能为空")
    if len(data) > max_size_bytes:
        raise BusinessException(CommonApiCode.BAD_REQUEST, f"文件大小不能超过 {max_mb} MB")
    return data


def _verify_content(file_type: FileType, data: bytes) -> str:
    if file_type.mimetype.startswith("text/"):
        if b"\x00" in data:
            raise BusinessException(CommonApiCode.BAD_REQUEST, "文件内容与扩展名不匹配")
        try:
            data.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise BusinessException(CommonApiCode.BAD_REQUEST, "文本文件必须为 UTF-8 编码") from exc
        return file_type.mimetype

    kind = filetype.guess(data)
    if kind is None:
        raise BusinessException(CommonApiCode.BAD_REQUEST, "无法识别的文件格式")
    if str(kind.mime) not in file_type.allowed_mimetypes:
        raise BusinessException(CommonApiCode.BAD_REQUEST, "文件内容与扩展名不匹配")
    return file_type.mimetype


class StorageService:
    def __init__(self, backend: StorageBackend) -> None:
        self.backend = backend

    async def save_upload(
        self,
        file: UploadFile,
        *,
        directory: str,
        category: FileCategory,
    ) -> StoredFile:
        ext = _extract_extension(file.filename)
        file_type = FileType.from_ext(ext)
        if file_type is None or file_type.category != category:
            raise BusinessException(CommonApiCode.BAD_REQUEST, f"不支持的文件格式: .{ext}")

        clean_dir = _normalize_directory(directory)
        data = await _read_file(file)
        content_type = _verify_content(file_type, data)

        now = utc_now()
        object_key = f"{clean_dir}/{now:%Y}/{now:%m}/{uuid_utils.uuid7().hex}.{file_type.extension}"
        await self.backend.save(object_key, data, content_type)

        return StoredFile(
            object_key=object_key,
            url=self.backend.build_url(object_key),
            original_filename=Path(file.filename or "").name,
            content_type=content_type,
            size=len(data),
        )

    async def delete(self, object_key: str) -> None:
        await self.backend.delete(object_key)

    async def exists(self, object_key: str, *, directory: str | None = None) -> bool:
        if "\\" in object_key:
            return False
        parts = object_key.split("/")
        if len(parts) < 2 or any(part in {"", ".", ".."} for part in parts):
            return False
        if directory is not None:
            clean_dir = _normalize_directory(directory)
            if not object_key.startswith(f"{clean_dir}/"):
                return False
        return await self.backend.exists(object_key)

    def build_url(self, object_key: str | None) -> str | None:
        if object_key is None:
            return None
        return self.backend.build_url(object_key)


storage_service = StorageService(
    LocalStorageBackend(
        base_dir=resolve_local_storage_dir(),
        public_base_url=settings.STORAGE_PUBLIC_BASE_URL,
    )
)
