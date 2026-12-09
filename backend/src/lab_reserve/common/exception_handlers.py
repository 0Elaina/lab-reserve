import logging
from collections.abc import Mapping, Sequence
from typing import Any

from fastapi import FastAPI, Request, status
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import ValidationError
from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from starlette.exceptions import HTTPException as StarletteHTTPException

from lab_reserve.common.api_code import ApiCode, CommonApiCode
from lab_reserve.common.exception import BusinessException
from lab_reserve.common.response import ApiResponse

logger = logging.getLogger(__name__)

_HTTP_STATUS_CODE_MAP: dict[int, ApiCode] = {
    status.HTTP_400_BAD_REQUEST: CommonApiCode.BAD_REQUEST,
    status.HTTP_401_UNAUTHORIZED: CommonApiCode.UNAUTHORIZED,
    status.HTTP_403_FORBIDDEN: CommonApiCode.FORBIDDEN,
    status.HTTP_404_NOT_FOUND: CommonApiCode.NOT_FOUND,
    status.HTTP_405_METHOD_NOT_ALLOWED: CommonApiCode.METHOD_NOT_ALLOWED,
    status.HTTP_409_CONFLICT: CommonApiCode.CONFLICT,
    status.HTTP_422_UNPROCESSABLE_CONTENT: CommonApiCode.VALIDATION_ERROR,
    status.HTTP_429_TOO_MANY_REQUESTS: CommonApiCode.TOO_MANY_REQUESTS,
    status.HTTP_503_SERVICE_UNAVAILABLE: CommonApiCode.SERVICE_UNAVAILABLE,
}

_VALIDATION_LOC_PREFIXES = frozenset({"body", "query", "path", "header", "cookie"})


def _error_response(
    api_code: ApiCode,
    message: str | None = None,
    http_status: int | None = None,
) -> JSONResponse:
    body = ApiResponse[None].error(api_code, message).model_dump()
    return JSONResponse(
        status_code=http_status if http_status is not None else api_code.http_status,
        content=body,
    )


def _format_validation_message(errors: Sequence[Mapping[str, Any]]) -> str:
    if not errors:
        return CommonApiCode.VALIDATION_ERROR.message
    first = errors[0]
    loc = [str(part) for part in first.get("loc", ())]
    if loc and loc[0] in _VALIDATION_LOC_PREFIXES:
        loc = loc[1:]
    msg = str(first.get("msg", CommonApiCode.VALIDATION_ERROR.message))
    if loc:
        return f"{'.'.join(loc)}: {msg}"
    return msg


def register_exception_handlers(app: FastAPI) -> None:
    @app.exception_handler(BusinessException)
    async def handle_business_exception(
        _request: Request,
        exc: BusinessException,
    ) -> JSONResponse:
        return _error_response(exc.api_code, exc.message)

    @app.exception_handler(RequestValidationError)
    async def handle_request_validation_error(
        _request: Request,
        exc: RequestValidationError,
    ) -> JSONResponse:
        message = _format_validation_message(exc.errors())
        return _error_response(CommonApiCode.VALIDATION_ERROR, message)

    @app.exception_handler(ValidationError)
    async def handle_pydantic_validation_error(
        _request: Request,
        exc: ValidationError,
    ) -> JSONResponse:
        message = _format_validation_message(exc.errors())
        return _error_response(CommonApiCode.VALIDATION_ERROR, message)

    @app.exception_handler(StarletteHTTPException)
    async def handle_http_exception(
        _request: Request,
        exc: StarletteHTTPException,
    ) -> JSONResponse:
        api_code = _HTTP_STATUS_CODE_MAP.get(
            exc.status_code,
            CommonApiCode.BAD_REQUEST
            if 400 <= exc.status_code < 500
            else CommonApiCode.INTERNAL_SERVER_ERROR,
        )
        return _error_response(api_code, http_status=exc.status_code)

    @app.exception_handler(IntegrityError)
    async def handle_integrity_error(
        request: Request,
        exc: IntegrityError,
    ) -> JSONResponse:
        logger.warning(
            "Database integrity error on %s %s: %s",
            request.method,
            request.url.path,
            exc.orig,
        )
        return _error_response(CommonApiCode.CONFLICT)

    @app.exception_handler(SQLAlchemyError)
    async def handle_sqlalchemy_error(
        request: Request,
        _exc: SQLAlchemyError,
    ) -> JSONResponse:
        logger.exception("Database error on %s %s", request.method, request.url.path)
        return _error_response(CommonApiCode.DATABASE_ERROR)

    @app.exception_handler(Exception)
    async def handle_unexpected_exception(
        request: Request,
        _exc: Exception,
    ) -> JSONResponse:
        logger.exception("Unhandled error on %s %s", request.method, request.url.path)
        return _error_response(CommonApiCode.INTERNAL_SERVER_ERROR)
