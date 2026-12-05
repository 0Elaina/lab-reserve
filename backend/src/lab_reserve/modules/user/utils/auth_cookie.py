from fastapi import Request, Response

from lab_reserve.common.auth.enums import AccountType
from lab_reserve.core.config import settings


def _resolve_cookie_target(account_type: AccountType) -> tuple[str, str]:
    # 按账号类型选择独立 Cookie 名称与路径 避免双端同域互相覆盖
    if account_type is AccountType.ADMIN:
        return settings.admin_refresh_cookie_name, settings.admin_refresh_cookie_path
    return settings.refresh_cookie_name, settings.refresh_cookie_path


def get_refresh_cookie(request: Request, account_type: AccountType) -> str | None:
    cookie_name, _ = _resolve_cookie_target(account_type)
    return request.cookies.get(cookie_name)


def set_refresh_cookie(
    response: Response,
    refresh_token: str,
    account_type: AccountType,
) -> None:
    # 刷新令牌通过对应端的 HttpOnly Cookie 下发并收窄路径作用域
    cookie_name, cookie_path = _resolve_cookie_target(account_type)
    response.set_cookie(
        key=cookie_name,
        value=refresh_token,
        max_age=settings.jwt_refresh_expire_days * 24 * 60 * 60,
        httponly=True,
        secure=settings.refresh_cookie_secure,
        samesite=settings.refresh_cookie_samesite,
        path=cookie_path,
    )


def clear_refresh_cookie(response: Response, account_type: AccountType) -> None:
    # 使用与下发时一致的属性清除对应端的刷新令牌 Cookie
    cookie_name, cookie_path = _resolve_cookie_target(account_type)
    response.delete_cookie(
        key=cookie_name,
        httponly=True,
        secure=settings.refresh_cookie_secure,
        samesite=settings.refresh_cookie_samesite,
        path=cookie_path,
    )
