from typing import Self

from pydantic import BaseModel

from lab_reserve.core.storage.base import StoredFile


class FileUploadResponse(BaseModel):
    object_key: str
    url: str
    original_filename: str
    content_type: str
    size: int

    @classmethod
    def of(cls, stored: StoredFile) -> Self:
        return cls(
            object_key=stored.object_key,
            url=stored.url,
            original_filename=stored.original_filename,
            content_type=stored.content_type,
            size=stored.size,
        )
