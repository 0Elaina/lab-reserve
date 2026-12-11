from fastapi import status

from lab_reserve.common.api_code import ApiCode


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


class UserProfileRule:
    NICKNAME_MIN_LENGTH = 1
    NICKNAME_MAX_LENGTH = 32
    EMAIL_MAX_LENGTH = 255
    PHONE_PATTERN = r"^[0-9+\-]{5,20}$"
    AVATAR_KEY_MAX_LENGTH = 255
