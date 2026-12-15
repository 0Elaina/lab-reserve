from datetime import datetime
from typing import Self

from pydantic import BaseModel, ConfigDict, Field

from lab_reserve.modules.lab.models import LabCategory


class LabCategoryRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    name: str = Field(min_length=1, max_length=32)
    description: str | None = Field(default=None, max_length=200)
    sort_order: int = Field(default=0, ge=0, le=9999)


class LabCategoryResponse(BaseModel):
    id: str
    name: str
    description: str | None = None
    sort_order: int
    created_at: datetime
    updated_at: datetime

    @classmethod
    def of(cls, category: LabCategory) -> Self:
        return cls(
            id=str(category.id),
            name=category.name,
            description=category.description,
            sort_order=category.sort_order,
            created_at=category.created_at,
            updated_at=category.updated_at,
        )


class LabCategoryWithCountResponse(LabCategoryResponse):
    lab_count: int

    @classmethod
    def of(cls, category: LabCategory, *, lab_count: int = 0) -> Self:
        return cls(
            id=str(category.id),
            name=category.name,
            description=category.description,
            sort_order=category.sort_order,
            created_at=category.created_at,
            updated_at=category.updated_at,
            lab_count=lab_count,
        )
