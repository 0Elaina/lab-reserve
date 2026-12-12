from dataclasses import dataclass

from fastapi import status


@dataclass(frozen=True)
class ApiCode:
    http_status: int
    code: str
    message: str


class CommonApiCode:
    SUCCESS = ApiCode(status.HTTP_200_OK, "SUCCESS", "响应成功")
    BAD_REQUEST = ApiCode(status.HTTP_400_BAD_REQUEST, "BAD_REQUEST", "请求参数错误")
    UNAUTHORIZED = ApiCode(status.HTTP_401_UNAUTHORIZED, "UNAUTHORIZED", "未登录或登录已过期")
    FORBIDDEN = ApiCode(status.HTTP_403_FORBIDDEN, "FORBIDDEN", "无权限访问")
    ACCOUNT_DISABLED = ApiCode(status.HTTP_403_FORBIDDEN, "ACCOUNT_DISABLED", "账号已被禁用")
    NOT_FOUND = ApiCode(status.HTTP_404_NOT_FOUND, "NOT_FOUND", "请求的资源不存在")
    METHOD_NOT_ALLOWED = ApiCode(
        status.HTTP_405_METHOD_NOT_ALLOWED,
        "METHOD_NOT_ALLOWED",
        "请求方法不允许",
    )
    CONFLICT = ApiCode(status.HTTP_409_CONFLICT, "CONFLICT", "数据冲突")
    VALIDATION_ERROR = ApiCode(
        status.HTTP_422_UNPROCESSABLE_CONTENT,
        "VALIDATION_ERROR",
        "参数校验失败",
    )
    TOO_MANY_REQUESTS = ApiCode(
        status.HTTP_429_TOO_MANY_REQUESTS,
        "TOO_MANY_REQUESTS",
        "请求过于频繁, 请稍后再试",
    )
    DATABASE_ERROR = ApiCode(
        status.HTTP_500_INTERNAL_SERVER_ERROR,
        "DATABASE_ERROR",
        "数据库操作异常",
    )
    INTERNAL_SERVER_ERROR = ApiCode(
        status.HTTP_500_INTERNAL_SERVER_ERROR,
        "INTERNAL_SERVER_ERROR",
        "服务器内部错误",
    )
    SERVICE_UNAVAILABLE = ApiCode(
        status.HTTP_503_SERVICE_UNAVAILABLE,
        "SERVICE_UNAVAILABLE",
        "服务暂不可用",
    )
