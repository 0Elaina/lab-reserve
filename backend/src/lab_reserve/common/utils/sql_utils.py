from sqlalchemy import ColumnElement
from sqlalchemy.orm import InstrumentedAttribute

LIKE_ESCAPE_CHAR = "\\"


def escape_like(value: str) -> str:
    # 转义 SQL 模糊查询通配符与转义符 避免下划线和百分号被误解析
    return (
        value.replace(LIKE_ESCAPE_CHAR, LIKE_ESCAPE_CHAR * 2)
        .replace("%", f"{LIKE_ESCAPE_CHAR}%")
        .replace("_", f"{LIKE_ESCAPE_CHAR}_")
    )


def ilike_contains(
    column: InstrumentedAttribute[str] | InstrumentedAttribute[str | None],
    keyword: str,
) -> ColumnElement[bool]:
    # 构造带转义声明的不区分大小写包含匹配条件
    return column.ilike(f"%{escape_like(keyword)}%", escape=LIKE_ESCAPE_CHAR)
