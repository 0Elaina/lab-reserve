from fastapi import status

from lab_reserve.common.api_code import ApiCode

PHONE_PATTERN = r"^[0-9+\-]{5,20}$"


class UserApiCode:
    USER_NOT_FOUND = ApiCode(
        status.HTTP_404_NOT_FOUND,
        "USER_NOT_FOUND",
        "用户不存在",
    )
    INVALID_AVATAR = ApiCode(
        status.HTTP_400_BAD_REQUEST,
        "INVALID_AVATAR",
        "无效的头像文件",
    )
