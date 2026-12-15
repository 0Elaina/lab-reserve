from datetime import date, datetime

from pydantic import BaseModel

from lab_reserve.modules.lab.enums import LabStatus
from lab_reserve.modules.reservation.enums import ReservationStatus


class TimeRangeItem(BaseModel):
    start_time: datetime
    end_time: datetime


class OccupiedTimeRangeItem(TimeRangeItem):
    status: ReservationStatus


class LabAvailabilityResponse(BaseModel):
    lab_id: str
    lab_status: LabStatus
    date: date
    timezone: str
    slot_minutes: int
    open_ranges: list[TimeRangeItem]
    occupied_ranges: list[OccupiedTimeRangeItem]
    available_ranges: list[TimeRangeItem]
