from collections.abc import Callable, Sequence
from typing import Annotated, Any, Self

from fastapi import Query
from fastapi_pagination.api import set_page
from fastapi_pagination.bases import AbstractParams, BasePage, RawParams
from fastapi_pagination.ext.sqlalchemy import apaginate
from pydantic import BaseModel, Field
from sqlalchemy import Select
from sqlalchemy.ext.asyncio import AsyncSession


class PaginationDefaults:
    PAGE = 1
    PAGE_SIZE = 20
    MAX_PAGE_SIZE = 100


class PageQuery(BaseModel, AbstractParams):
    page: int = Field(default=PaginationDefaults.PAGE, ge=1)
    page_size: int = Field(
        default=PaginationDefaults.PAGE_SIZE,
        ge=1,
        le=PaginationDefaults.MAX_PAGE_SIZE,
    )

    def to_raw_params(self) -> RawParams:
        return RawParams(
            limit=self.page_size,
            offset=self.page_size * (self.page - 1),
        )


PageQueryDep = Annotated[PageQuery, Query()]


class PageResult[T](BasePage[T]):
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
        # 按 PageQuery 参数构建四字段精简分页结果
        if not isinstance(params, PageQuery):
            raise TypeError("PageResult must be used with PageQuery")

        return cls(
            items=items,
            total=total or 0,
            page=params.page,
            page_size=params.page_size,
            **kwargs,
        )


def map_page[T, U](page: PageResult[T], mapper: Callable[[T], U]) -> PageResult[U]:
    # 保留分页元信息 将当前页元素逐项转换为目标响应模型
    return PageResult(
        items=[mapper(item) for item in page.items],
        total=page.total,
        page=page.page,
        page_size=page.page_size,
    )


async def paginate[T](
    session: AsyncSession,
    stmt: Select[T],
    params: PageQuery,
    *,
    unique: bool = True,
) -> PageResult[T]:
    # 委托 fastapi-pagination 执行异步统计与分页查询
    with set_page(PageResult):
        return await apaginate(session, stmt, params, unique=unique)
