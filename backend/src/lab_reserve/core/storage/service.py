from dataclasses import dataclass
from enum import Enum, StrEnum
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

_KB = 1024
_MB = 1024 * _KB
_CHUNK_SIZE = 64 * _KB


class FileExt(StrEnum):
    JPG = "jpg"
    JPEG = "jpeg"
    PNG = "png"
    WEBP = "webp"
    GIF = "gif"
    PDF = "pdf"
    DOC = "doc"
    DOCX = "docx"
    XLS = "xls"
    XLSX = "xlsx"
    PPT = "ppt"
    PPTX = "pptx"
    TXT = "txt"
    MD = "md"
    CSV = "csv"
    ZIP = "zip"


_IMAGE_EXTENSIONS = frozenset({FileExt.JPG, FileExt.JPEG, FileExt.PNG, FileExt.WEBP, FileExt.GIF})
_DOCUMENT_EXTENSIONS = frozenset(
    {
        FileExt.PDF,
        FileExt.DOC,
        FileExt.DOCX,
        FileExt.XLS,
        FileExt.XLSX,
        FileExt.PPT,
        FileExt.PPTX,
        FileExt.TXT,
        FileExt.MD,
        FileExt.CSV,
    }
)

_EXT_ALIAS_MAP: dict[FileExt, FileExt] = {
    FileExt.JPEG: FileExt.JPG,
}
_OLE2_EXTENSIONS = frozenset({FileExt.DOC, FileExt.XLS, FileExt.PPT})
_OOXML_EXTENSIONS = frozenset({FileExt.DOCX, FileExt.XLSX, FileExt.PPTX})
_PLAIN_TEXT_MIME_MAP: dict[FileExt, str] = {
    FileExt.TXT: "text/plain",
    FileExt.MD: "text/markdown",
    FileExt.CSV: "text/csv",
}


@dataclass(frozen=True)
class FileRule:
    allowed_extensions: frozenset[FileExt]
    max_size_bytes: int


class FileType(Enum):
    IMAGE = FileRule(_IMAGE_EXTENSIONS, 5 * _MB)
    DOCUMENT = FileRule(_DOCUMENT_EXTENSIONS, 20 * _MB)

    @property
    def rule(self) -> FileRule:
        return self.value

    @property
    def allowed_extensions(self) -> frozenset[FileExt]:
        return self.value.allowed_extensions

    @property
    def max_size_bytes(self) -> int:
        return self.value.max_size_bytes


def resolve_local_storage_dir() -> Path:
    storage_path = Path(settings.STORAGE_LOCAL_DIR)
    if not storage_path.is_absolute():
        storage_path = BASE_DIR / storage_path
    storage_path.mkdir(parents=True, exist_ok=True)
    return storage_path


def _extract_extension(filename: str | None) -> FileExt:
    if not filename:
        raise BusinessException(CommonApiCode.BAD_REQUEST, "文件名不能为空")
    raw_ext = Path(filename).suffix.lower().lstrip(".")
    if not raw_ext:
        raise BusinessException(CommonApiCode.BAD_REQUEST, "文件缺少扩展名")
    try:
        return FileExt(raw_ext)
    except ValueError as exc:
        raise BusinessException(
            CommonApiCode.BAD_REQUEST,
            f"不支持的文件格式: .{raw_ext}",
        ) from exc


def _normalize_directory(directory: str) -> str:
    parts = [part for part in directory.strip("/").split("/") if part]
    if not parts or any(part in {".", ".."} for part in parts):
        raise BusinessException(CommonApiCode.BAD_REQUEST, "非法的存储目录")
    return "/".join(parts)


async def _read_with_limit(file: UploadFile, max_size_bytes: int) -> bytes:
    chunks: list[bytes] = []
    total = 0
    while chunk := await file.read(_CHUNK_SIZE):
        total += len(chunk)
        if total > max_size_bytes:
            max_mb = max_size_bytes / _MB
            raise BusinessException(
                CommonApiCode.BAD_REQUEST,
                f"文件大小不能超过 {max_mb:g} MB",
            )
        chunks.append(chunk)
    if total == 0:
        raise BusinessException(CommonApiCode.BAD_REQUEST, "上传的文件不能为空")
    return b"".join(chunks)


def _detect_and_verify_content_type(ext: FileExt, data: bytes) -> str:
    if ext in _PLAIN_TEXT_MIME_MAP:
        if b"\x00" in data:
            raise BusinessException(CommonApiCode.BAD_REQUEST, "文件内容与扩展名不匹配")
        try:
            data.decode("utf-8")
        except UnicodeDecodeError as exc:
            raise BusinessException(
                CommonApiCode.BAD_REQUEST,
                "文本文件必须为 UTF-8 编码",
            ) from exc
        return _PLAIN_TEXT_MIME_MAP[ext]

    kind = filetype.guess(data)
    if kind is None:
        raise BusinessException(CommonApiCode.BAD_REQUEST, "无法识别的文件格式")

    try:
        detected_ext = FileExt(str(kind.extension).lower())
    except ValueError as exc:
        raise BusinessException(CommonApiCode.BAD_REQUEST, "文件内容与扩展名不匹配") from exc

    expected_ext = _EXT_ALIAS_MAP.get(ext, ext)
    is_match = (
        detected_ext == expected_ext
        or (expected_ext in _OLE2_EXTENSIONS and detected_ext in _OLE2_EXTENSIONS)
        or (expected_ext in _OOXML_EXTENSIONS and detected_ext in {expected_ext, FileExt.ZIP})
    )
    if not is_match:
        raise BusinessException(CommonApiCode.BAD_REQUEST, "文件内容与扩展名不匹配")

    return str(kind.mime)


class StorageService:
    def __init__(self, backend: StorageBackend) -> None:
        self.backend = backend

    async def save_upload(
        self,
        file: UploadFile,
        *,
        directory: str,
        rule: FileType | FileRule,
    ) -> StoredFile:
        effective_rule = rule.rule if isinstance(rule, FileType) else rule
        ext = _extract_extension(file.filename)
        if ext not in effective_rule.allowed_extensions:
            raise BusinessException(CommonApiCode.BAD_REQUEST, f"不支持的文件格式: .{ext}")

        clean_dir = _normalize_directory(directory)
        data = await _read_with_limit(file, effective_rule.max_size_bytes)
        content_type = _detect_and_verify_content_type(ext, data)

        now = utc_now()
        object_key = f"{clean_dir}/{now:%Y}/{now:%m}/{uuid_utils.uuid7().hex}.{ext}"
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

    async def exists(self, object_key: str) -> bool:
        return await self.backend.exists(object_key)

    def build_url(self, object_key: str) -> str:
        return self.backend.build_url(object_key)


storage_service = StorageService(
    LocalStorageBackend(
        base_dir=resolve_local_storage_dir(),
        public_base_url=settings.STORAGE_PUBLIC_BASE_URL,
    )
)
