from datetime import datetime, time
from typing import Self

from fastapi import Query
from pydantic import BaseModel, ConfigDict, Field, PositiveInt, model_validator

from lab_reserve.common.pagination import PageQuery
from lab_reserve.modules.lab.enums import LabStatus
from lab_reserve.modules.lab.models import Lab, LabOpenHour


class LabOpenHourItem(BaseModel):
    day_of_week: int = Field(ge=1, le=7)
    open_time: time
    close_time: time

    @model_validator(mode="after")
    def _validate_time_range(self) -> Self:
        if self.open_time.tzinfo is not None or self.close_time.tzinfo is not None:
            raise ValueError("开放时间不能包含时区信息")
        if (
            self.open_time.second != 0
            or self.open_time.microsecond != 0
            or self.close_time.second != 0
            or self.close_time.microsecond != 0
        ):
            raise ValueError("开放时间须精确到分钟")
        if self.open_time >= self.close_time:
            raise ValueError("开始时间必须早于结束时间")
        return self

    @classmethod
    def of(cls, item: LabOpenHour) -> Self:
        return cls(
            day_of_week=item.day_of_week,
            open_time=item.open_time,
            close_time=item.close_time,
        )


class LabListQuery(PageQuery):
    keyword: str | None = Query(None, max_length=64)
    category_id: int | None = Query(None, ge=1)
    min_capacity: int | None = Query(None, ge=1)
    status: LabStatus | None = Query(None)


class LabUpsertRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    category_id: int = Field(ge=1)
    name: str = Field(min_length=1, max_length=64)
    location: str = Field(min_length=1, max_length=100)
    capacity: int = Field(ge=1, le=1000)
    description: str | None = Field(default=None, max_length=2000)
    cover_key: str | None = Field(default=None, min_length=1, max_length=255)


class UpdateLabStatusRequest(BaseModel):
    status: LabStatus


class BatchLabIdsRequest(BaseModel):
    ids: list[PositiveInt] = Field(min_length=1, max_length=100)


class BatchUpdateLabStatusRequest(BatchLabIdsRequest):
    status: LabStatus


class ReplaceLabOpenHoursRequest(BaseModel):
    items: list[LabOpenHourItem] = Field(default_factory=list, max_length=70)


class LabListItemResponse(BaseModel):
    id: str
    category_id: str
    category_name: str
    name: str
    location: str
    capacity: int
    cover_url: str | None = None
    status: LabStatus
    created_at: datetime
    updated_at: datetime

    @classmethod
    def of(
        cls,
        lab: Lab,
        *,
        category_name: str,
        cover_url: str | None = None,
    ) -> Self:
        return cls(
            id=str(lab.id),
            category_id=str(lab.category_id),
            category_name=category_name,
            name=lab.name,
            location=lab.location,
            capacity=lab.capacity,
            cover_url=cover_url,
            status=LabStatus(lab.status),
            created_at=lab.created_at,
            updated_at=lab.updated_at,
        )


class LabDetailResponse(LabListItemResponse):
    description: str | None = None
    open_hours: list[LabOpenHourItem]

    @classmethod
    def of(
        cls,
        lab: Lab,
        *,
        category_name: str,
        cover_url: str | None = None,
        open_hours: list[LabOpenHourItem] | None = None,
    ) -> Self:
        return cls(
            id=str(lab.id),
            category_id=str(lab.category_id),
            category_name=category_name,
            name=lab.name,
            location=lab.location,
            capacity=lab.capacity,
            cover_url=cover_url,
            status=LabStatus(lab.status),
            created_at=lab.created_at,
            updated_at=lab.updated_at,
            description=lab.description,
            open_hours=open_hours or [],
        )


class LabManageDetailResponse(LabDetailResponse):
    cover_key: str | None = None

    @classmethod
    def of(
        cls,
        lab: Lab,
        *,
        category_name: str,
        cover_url: str | None = None,
        open_hours: list[LabOpenHourItem] | None = None,
    ) -> Self:
        return cls(
            id=str(lab.id),
            category_id=str(lab.category_id),
            category_name=category_name,
            name=lab.name,
            location=lab.location,
            capacity=lab.capacity,
            cover_url=cover_url,
            status=LabStatus(lab.status),
            created_at=lab.created_at,
            updated_at=lab.updated_at,
            description=lab.description,
            open_hours=open_hours or [],
            cover_key=lab.cover_key,
        )
