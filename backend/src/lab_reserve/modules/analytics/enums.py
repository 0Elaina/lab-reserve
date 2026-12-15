from enum import StrEnum


class TrendGranularity(StrEnum):
    DAY = "day"
    WEEK = "week"
    MONTH = "month"


class LabRankingSortBy(StrEnum):
    RESERVATION_COUNT = "reservation_count"
    APPROVED_HOURS = "approved_hours"
    UTILIZATION_RATE = "utilization_rate"
