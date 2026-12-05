import logging

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

from lab_reserve.common.web.response import ApiCode, ApiResponse, CommonApiCode
from lab_reserve.core.storage import FileStorageError

logger = logging.getLogger(__name__)

_HTTP_STATUS_CODE_MAP: dict[int, ApiCode] = {
    status.HTTP_400_BAD_REQUEST: CommonApiCode.BAD_REQUEST,
    status.HTTP_401_UNAUTHORIZED: CommonApiCode.UNAUTHORIZED,
    status.HTTP_403_FORBIDDEN: CommonApiCode.FORBIDDEN,
    status.HTTP_404_NOT_FOUND: CommonApiCode.NOT_FOUND,
    status.HTTP_405_METHOD_NOT_ALLOWED: CommonApiCode.METHOD_NOT_ALLOWED,
    status.HTTP_409_CONFLICT: CommonApiCode.CONFLICT,
    status.HTTP_422_UNPROCESSABLE_CONTENT: CommonApiCode.VALIDATION_ERROR,
    status.HTTP_500_INTERNAL_SERVER_ERROR: CommonApiCode.INTERNAL_SERVER_ERROR,
}

_VALIDATION_LOC_PREFIXES = frozenset({"body", "query", "path", "header", "cookie"})


class BusinessException(Exception):
    def __init__(self, api_code: ApiCode, message: str | None = None) -> None:
        self.api_code = api_code
        self.message = message if message is not None else api_code.message
        super().__init__(self.message)


def _build_error_response(
    api_code: ApiCode,
    message: str | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    # 将错误码封装为统一 JSON 错误响应
    payload = ApiResponse[None].error(api_code, message).model_dump()
    return JSONResponse(
        status_code=api_code.http_status,
        content=payload,
        headers=headers,
    )


def _format_validation_error(exc: RequestValidationError) -> str:
    # 提取首条校验失败字段与提示并拼装为简短文案
    errors = exc.errors()
    if not errors:
        return CommonApiCode.VALIDATION_ERROR.message

    first_error = errors[0]
    loc = list(first_error.get("loc", ()))
    if len(loc) > 1 and loc[0] in _VALIDATION_LOC_PREFIXES:
        loc = loc[1:]

    field = ".".join(str(part) for part in loc)
    msg = str(first_error.get("msg", CommonApiCode.VALIDATION_ERROR.message))
    return f"{field}: {msg}" if field else msg


def register_exception_handlers(app: FastAPI) -> None:
    # 为 FastAPI 应用注册业务、文件、校验、HTTP 与兜底全局异常处理器
    @app.exception_handler(BusinessException)
    async def handle_business_exception(
        request: Request,
        exc: BusinessException,
    ) -> JSONResponse:
        # 记录业务异常告警并按业务错误码返回响应
        logger.warning(
            "业务异常 method=%s path=%s code=%s message=%s",
            request.method,
            request.url.path,
            exc.api_code.code,
            exc.message,
        )
        return _build_error_response(exc.api_code, exc.message)

    @app.exception_handler(FileStorageError)
    async def handle_file_storage_exception(
        request: Request,
        exc: FileStorageError,
    ) -> JSONResponse:
        # 将文件存储异常映射为 413 或 400 统一错误响应
        http_status = (
            status.HTTP_413_CONTENT_TOO_LARGE
            if exc.code == "FILE_TOO_LARGE"
            else status.HTTP_400_BAD_REQUEST
        )
        logger.warning(
            "文件存储异常 method=%s path=%s code=%s message=%s",
            request.method,
            request.url.path,
            exc.code,
            exc.message,
        )
        return _build_error_response(ApiCode(http_status, exc.code, exc.message))

    @app.exception_handler(RequestValidationError)
    async def handle_validation_exception(
        request: Request,
        exc: RequestValidationError,
    ) -> JSONResponse:
        # 拦截参数校验失败并返回 422 简短错误提示
        message = _format_validation_error(exc)
        logger.warning(
            "请求参数校验失败 method=%s path=%s message=%s",
            request.method,
            request.url.path,
            message,
        )
        return _build_error_response(CommonApiCode.VALIDATION_ERROR, message)

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_exception(
        request: Request,
        exc: StarletteHTTPException,
    ) -> JSONResponse:
        # 将框架层 HTTP 异常转换为统一响应格式并透传原有响应头
        headers = dict(exc.headers) if exc.headers else None
        api_code = _HTTP_STATUS_CODE_MAP.get(exc.status_code)
        logger.warning(
            "HTTP 异常 method=%s path=%s status=%s",
            request.method,
            request.url.path,
            exc.status_code,
        )
        if api_code is not None:
            return _build_error_response(api_code, headers=headers)

        fallback_code = ApiCode(
            http_status=exc.status_code,
            code=f"HTTP_{exc.status_code}",
            message=str(exc.detail) if exc.detail else "请求处理失败",
        )
        return _build_error_response(fallback_code, headers=headers)

    @app.exception_handler(Exception)
    async def handle_unexpected_exception(
        request: Request,
        _exc: Exception,
    ) -> JSONResponse:
        # 未知异常记录完整堆栈 对外仅返回脱敏提示
        logger.exception("服务未预期异常 method=%s path=%s", request.method, request.url.path)
        return _build_error_response(CommonApiCode.INTERNAL_SERVER_ERROR)
