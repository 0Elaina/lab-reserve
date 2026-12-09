from fastapi import status

from lab_reserve.common.api_code import ApiCode


class AuthApiCode:
    INVALID_CREDENTIALS = ApiCode(
        status.HTTP_401_UNAUTHORIZED,
        "INVALID_CREDENTIALS",
        "用户名或密码错误",
    )
    ACCOUNT_DISABLED = ApiCode(
        status.HTTP_403_FORBIDDEN,
        "ACCOUNT_DISABLED",
        "账号已被禁用",
    )
    USERNAME_ALREADY_EXISTS = ApiCode(
        status.HTTP_409_CONFLICT,
        "USERNAME_ALREADY_EXISTS",
        "用户名已存在",
    )
    PORTAL_ACCESS_DENIED = ApiCode(
        status.HTTP_403_FORBIDDEN,
        "PORTAL_ACCESS_DENIED",
        "当前账号无权登录该入口",
    )
