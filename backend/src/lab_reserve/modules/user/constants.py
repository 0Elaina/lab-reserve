from fastapi import status

from lab_reserve.common.web.response import ApiCode


class AccountPattern:
    USERNAME = r"^[A-Za-z0-9_.-]{3,32}$"
    PASSWORD = r"^[!-~]{8,64}$"


class AccountApiCode:
    USERNAME_ALREADY_EXISTS = ApiCode(
        status.HTTP_409_CONFLICT,
        "USERNAME_ALREADY_EXISTS",
        "用户名已存在",
    )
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
    INVALID_REFRESH_TOKEN = ApiCode(
        status.HTTP_401_UNAUTHORIZED,
        "INVALID_REFRESH_TOKEN",
        "登录态已失效 请重新登录",
    )
    ACCOUNT_NOT_FOUND = ApiCode(
        status.HTTP_404_NOT_FOUND,
        "ACCOUNT_NOT_FOUND",
        "账号不存在",
    )
    INVALID_OLD_PASSWORD = ApiCode(
        status.HTTP_400_BAD_REQUEST,
        "INVALID_OLD_PASSWORD",
        "原密码错误",
    )
    INVALID_ACCOUNT_ROLE = ApiCode(
        status.HTTP_400_BAD_REQUEST,
        "INVALID_ACCOUNT_ROLE",
        "账号类型与角色不匹配",
    )
    CANNOT_MODIFY_SELF_STATUS = ApiCode(
        status.HTTP_400_BAD_REQUEST,
        "CANNOT_MODIFY_SELF_STATUS",
        "不能禁用当前登录账号",
    )
