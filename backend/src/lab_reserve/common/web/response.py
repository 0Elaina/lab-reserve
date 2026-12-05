from dataclasses import dataclass
from typing import Self

from fastapi import status
from pydantic import BaseModel


@dataclass(frozen=True)
class ApiCode:
    http_status: int
    code: str
    message: str


class CommonApiCode:
    SUCCESS = ApiCode(status.HTTP_200_OK, "SUCCESS", "响应成功")
    BAD_REQUEST = ApiCode(status.HTTP_400_BAD_REQUEST, "BAD_REQUEST", "请求参数错误")
    UNAUTHORIZED = ApiCode(status.HTTP_401_UNAUTHORIZED, "UNAUTHORIZED", "未登录或登录已过期")
    FORBIDDEN = ApiCode(status.HTTP_403_FORBIDDEN, "FORBIDDEN", "无权限执行该操作")
    NOT_FOUND = ApiCode(status.HTTP_404_NOT_FOUND, "NOT_FOUND", "请求的资源不存在")
    METHOD_NOT_ALLOWED = ApiCode(
        status.HTTP_405_METHOD_NOT_ALLOWED,
        "METHOD_NOT_ALLOWED",
        "请求方法不允许",
    )
    CONFLICT = ApiCode(status.HTTP_409_CONFLICT, "CONFLICT", "资源状态冲突")
    VALIDATION_ERROR = ApiCode(
        status.HTTP_422_UNPROCESSABLE_CONTENT,
        "VALIDATION_ERROR",
        "请求参数校验失败",
    )
    INTERNAL_SERVER_ERROR = ApiCode(
        status.HTTP_500_INTERNAL_SERVER_ERROR,
        "INTERNAL_SERVER_ERROR",
        "服务器内部错误",
    )


class ApiResponse[T](BaseModel):
    code: str
    message: str
    data: T | None

    @classmethod
    def success(cls, data: T | None = None) -> Self:
        # 构造统一成功响应信封
        return cls(
            code=CommonApiCode.SUCCESS.code,
            message=CommonApiCode.SUCCESS.message,
            data=data,
        )

    @classmethod
    def error(cls, api_code: ApiCode, message: str | None = None) -> Self:
        # 失败响应统一保持 data 为空
        return cls(
            code=api_code.code,
            message=message if message is not None else api_code.message,
            data=None,
        )
