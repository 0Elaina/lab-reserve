from dataclasses import dataclass
from typing import Protocol


@dataclass(frozen=True)
class StoredFile:
    object_key: str
    url: str
    original_filename: str
    content_type: str
    size: int


class StorageBackend(Protocol):
    async def save(self, object_key: str, data: bytes, content_type: str) -> None: ...

    async def delete(self, object_key: str) -> None: ...

    async def exists(self, object_key: str) -> bool: ...

    def build_url(self, object_key: str) -> str: ...
