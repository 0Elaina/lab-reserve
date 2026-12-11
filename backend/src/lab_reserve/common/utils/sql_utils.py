from typing import Any

from sqlalchemy import ColumnElement, SQLColumnExpression, or_

# LIKE 查询使用的转义字符
LIKE_ESCAPE_CHAR = "!"


def escape_like(keyword: str | None) -> str:
    """转义 LIKE 通配符和转义字符"""
    if not keyword or not keyword.strip():
        return ""
    # 依次转义转义符自身与通配符
    return keyword.strip().replace("!", "!!").replace("%", "!%").replace("_", "!_")


def to_contains_like_pattern(keyword: str | None) -> str:
    """构建包含匹配的 LIKE 模式串"""
    return f"%{escape_like(keyword)}%"


def contains_ilike(
    keyword: str | None, *columns: SQLColumnExpression[Any]
) -> ColumnElement[bool] | None:
    """构建多列不区分大小写的包含匹配条件"""
    # 无有效列或关键词为空时跳过条件构建
    if not columns or not escape_like(keyword):
        return None

    pattern = to_contains_like_pattern(keyword)
    # 单列直接返回匹配表达式
    if len(columns) == 1:
        return columns[0].ilike(pattern, escape=LIKE_ESCAPE_CHAR)
    # 多列使用 OR 组合匹配表达式
    return or_(*(col.ilike(pattern, escape=LIKE_ESCAPE_CHAR) for col in columns))
