from fastapi import status

from lab_reserve.common.api_code import ApiCode

PHONE_PATTERN = r"^[0-9+\-]{5,20}$"


class UserApiCode:
    INVALID_OLD_PASSWORD = ApiCode(
        status.HTTP_400_BAD_REQUEST,
        "INVALID_OLD_PASSWORD",
        "原密码错误",
    )
    PASSWORD_UNCHANGED = ApiCode(
        status.HTTP_400_BAD_REQUEST,
        "PASSWORD_UNCHANGED",
        "新密码不能与原密码相同",
    )
