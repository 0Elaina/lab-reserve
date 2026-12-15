from fastapi import status

from lab_reserve.common.api_code import ApiCode


class LabApiCode:
    CATEGORY_NOT_FOUND = ApiCode(
        status.HTTP_404_NOT_FOUND,
        "CATEGORY_NOT_FOUND",
        "实验室分类不存在",
    )
    CATEGORY_ALREADY_EXISTS = ApiCode(
        status.HTTP_409_CONFLICT,
        "CATEGORY_ALREADY_EXISTS",
        "实验室分类名称已存在",
    )
    CATEGORY_IN_USE = ApiCode(
        status.HTTP_409_CONFLICT,
        "CATEGORY_IN_USE",
        "该分类下存在实验室, 无法删除",
    )
    LAB_NOT_FOUND = ApiCode(
        status.HTTP_404_NOT_FOUND,
        "LAB_NOT_FOUND",
        "实验室不存在",
    )
    LAB_ALREADY_EXISTS = ApiCode(
        status.HTTP_409_CONFLICT,
        "LAB_ALREADY_EXISTS",
        "实验室名称已存在",
    )
    LAB_IN_USE = ApiCode(
        status.HTTP_409_CONFLICT,
        "LAB_IN_USE",
        "该实验室存在关联记录, 无法删除",
    )
    INVALID_COVER = ApiCode(
        status.HTTP_400_BAD_REQUEST,
        "INVALID_COVER",
        "无效的封面图片",
    )
    INVALID_OPEN_HOURS = ApiCode(
        status.HTTP_400_BAD_REQUEST,
        "INVALID_OPEN_HOURS",
        "开放时间段存在重叠或格式错误",
    )
