from collections.abc import Sequence
from typing import Any, Self

from fastapi import Query
from fastapi_pagination import set_page
from fastapi_pagination.bases import AbstractPage, AbstractParams, RawParams
from fastapi_pagination.ext.sqlalchemy import apaginate
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession


class PageQuery(BaseModel, AbstractParams):
    page: int = Query(1, ge=1, description="页码")
    page_size: int = Query(20, ge=1, le=100, description="每页条数")

    def to_raw_params(self) -> RawParams:
        return RawParams(
            limit=self.page_size,
            offset=self.page_size * (self.page - 1),
        )


class PageResult[T](AbstractPage[T]):
    items: list[T]
    total: int
    page: int
    page_size: int

    __params_type__ = PageQuery

    @classmethod
    def create(
        cls,
        items: Sequence[T],
        params: AbstractParams,
        *,
        total: int | None = None,
        **kwargs: Any,
    ) -> Self:
        if not isinstance(params, PageQuery):
            raise TypeError("PageResult 必须配合 PageQuery 使用")
        return cls(
            items=list(items),
            total=total if total is not None else 0,
            page=params.page,
            page_size=params.page_size,
        )


async def paginate_query(
    session: AsyncSession,
    query: Any,
    params: PageQuery,
    *,
    transformer: Any = None,
) -> PageResult[Any]:
    with set_page(PageResult):
        result: PageResult[Any] = await apaginate(
            session,
            query,
            params,
            transformer=transformer,
        )
        return result
