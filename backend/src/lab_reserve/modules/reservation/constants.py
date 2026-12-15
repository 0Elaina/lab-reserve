from fastapi import status

from lab_reserve.common.api_code import ApiCode


class ReservationApiCode:
    RESERVATION_NOT_FOUND = ApiCode(
        status.HTTP_404_NOT_FOUND,
        "RESERVATION_NOT_FOUND",
        "预约记录不存在",
    )
    LAB_UNAVAILABLE = ApiCode(
        status.HTTP_400_BAD_REQUEST,
        "LAB_UNAVAILABLE",
        "实验室当前不可预约",
    )
    INVALID_RESERVATION_TIME = ApiCode(
        status.HTTP_400_BAD_REQUEST,
        "INVALID_RESERVATION_TIME",
        "预约时间不符合规则",
    )
    OUTSIDE_OPEN_HOURS = ApiCode(
        status.HTTP_400_BAD_REQUEST,
        "OUTSIDE_OPEN_HOURS",
        "预约时段不在实验室开放时间内",
    )
    EXCEEDS_LAB_CAPACITY = ApiCode(
        status.HTTP_400_BAD_REQUEST,
        "EXCEEDS_LAB_CAPACITY",
        "预约人数超出实验室最大容纳人数",
    )
    RESERVATION_LIMIT_EXCEEDED = ApiCode(
        status.HTTP_400_BAD_REQUEST,
        "RESERVATION_LIMIT_EXCEEDED",
        "当前有效预约数量已达上限",
    )
    RESERVATION_CONFLICT = ApiCode(
        status.HTTP_409_CONFLICT,
        "RESERVATION_CONFLICT",
        "所选时段与已有预约冲突",
    )
    RESERVATION_STATUS_INVALID = ApiCode(
        status.HTTP_409_CONFLICT,
        "RESERVATION_STATUS_INVALID",
        "当前预约状态不允许执行此操作",
    )
    RESERVATION_EXPIRED = ApiCode(
        status.HTTP_409_CONFLICT,
        "RESERVATION_EXPIRED",
        "预约已过允许操作时间",
    )
