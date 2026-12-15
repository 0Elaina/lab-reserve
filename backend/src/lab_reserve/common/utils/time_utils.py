from datetime import UTC, datetime
from zoneinfo import ZoneInfo

from lab_reserve.core.config import settings


def utc_now() -> datetime:
    return datetime.now(UTC)


def get_app_timezone() -> ZoneInfo:
    return ZoneInfo(settings.APP_TIMEZONE)


def to_app_tz(value: datetime) -> datetime:
    if value.tzinfo is None:
        raise ValueError("必须传入带时区的 datetime")
    return value.astimezone(get_app_timezone())
