import asyncio
from pathlib import Path

from lab_reserve.common.api_code import CommonApiCode
from lab_reserve.common.exception import BusinessException


class LocalStorageBackend:
    def __init__(self, base_dir: Path, public_base_url: str) -> None:
        self.base_dir = base_dir.resolve()
        self.base_dir.mkdir(parents=True, exist_ok=True)
        self.public_base_url = public_base_url.rstrip("/")

    def _resolve_path(self, object_key: str) -> Path:
        clean_key = object_key.lstrip("/")
        target = (self.base_dir / clean_key).resolve()
        if not target.is_relative_to(self.base_dir) or target == self.base_dir:
            raise BusinessException(CommonApiCode.BAD_REQUEST, "非法的文件路径")
        return target

    def _write_sync(self, target: Path, data: bytes) -> None:
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(data)

    def _delete_sync(self, target: Path) -> None:
        if target.is_file():
            target.unlink()

    async def save(self, object_key: str, data: bytes, content_type: str) -> None:
        del content_type
        target = self._resolve_path(object_key)
        await asyncio.to_thread(self._write_sync, target, data)

    async def delete(self, object_key: str) -> None:
        target = self._resolve_path(object_key)
        await asyncio.to_thread(self._delete_sync, target)

    async def exists(self, object_key: str) -> bool:
        target = self._resolve_path(object_key)
        return await asyncio.to_thread(target.is_file)

    def build_url(self, object_key: str) -> str:
        clean_key = object_key.lstrip("/")
        return f"{self.public_base_url}/{clean_key}"
