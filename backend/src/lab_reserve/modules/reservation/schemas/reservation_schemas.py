from datetime import datetime
from typing import Self

from fastapi import Query
from pydantic import AwareDatetime, BaseModel, ConfigDict, Field, model_validator

from lab_reserve.common.enums import AccountType
from lab_reserve.common.pagination import PageQuery
from lab_reserve.modules.lab.models import Lab
from lab_reserve.modules.reservation.enums import ReservationLogAction, ReservationStatus
from lab_reserve.modules.reservation.models import Reservation, ReservationLog
from lab_reserve.modules.user.models import UserAccount


class CreateReservationRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    lab_id: int = Field(ge=1)
    start_time: AwareDatetime
    end_time: AwareDatetime
    attendee_count: int = Field(ge=1, le=1000)
    purpose: str = Field(min_length=1, max_length=200)

    @model_validator(mode="after")
    def _validate_time_range(self) -> Self:
        if self.start_time >= self.end_time:
            raise ValueError("开始时间必须早于结束时间")
        return self


class ReservationListQuery(PageQuery):
    status: ReservationStatus | None = Query(None)
    lab_id: int | None = Query(None, ge=1)
    start_from: AwareDatetime | None = Query(None)
    end_to: AwareDatetime | None = Query(None)


class ReservationManageListQuery(ReservationListQuery):
    user_id: int | None = Query(None, ge=1)
    keyword: str | None = Query(None, max_length=64)


class ReservationLogItem(BaseModel):
    id: str
    action: ReservationLogAction
    from_status: ReservationStatus | None = None
    to_status: ReservationStatus
    operator_id: str
    operator_type: AccountType
    operator_name: str
    remark: str | None = None
    created_at: datetime

    @classmethod
    def of(cls, log: ReservationLog, *, operator_name: str) -> Self:
        return cls(
            id=str(log.id),
            action=ReservationLogAction(log.action),
            from_status=ReservationStatus(log.from_status) if log.from_status is not None else None,
            to_status=ReservationStatus(log.to_status),
            operator_id=str(log.operator_id),
            operator_type=AccountType(log.operator_type),
            operator_name=operator_name,
            remark=log.remark,
            created_at=log.created_at,
        )


class ReservationListItemResponse(BaseModel):
    id: str
    lab_id: str
    lab_name: str
    lab_location: str
    start_time: datetime
    end_time: datetime
    attendee_count: int
    purpose: str
    status: ReservationStatus
    created_at: datetime
    updated_at: datetime

    @classmethod
    def of(cls, reservation: Reservation, *, lab: Lab) -> Self:
        return cls(
            id=str(reservation.id),
            lab_id=str(reservation.lab_id),
            lab_name=lab.name,
            lab_location=lab.location,
            start_time=reservation.start_time,
            end_time=reservation.end_time,
            attendee_count=reservation.attendee_count,
            purpose=reservation.purpose,
            status=ReservationStatus(reservation.status),
            created_at=reservation.created_at,
            updated_at=reservation.updated_at,
        )


class ReservationDetailResponse(ReservationListItemResponse):
    logs: list[ReservationLogItem]

    @classmethod
    def of_detail(
        cls,
        reservation: Reservation,
        *,
        lab: Lab,
        logs: list[ReservationLogItem],
    ) -> Self:
        return cls(
            id=str(reservation.id),
            lab_id=str(reservation.lab_id),
            lab_name=lab.name,
            lab_location=lab.location,
            start_time=reservation.start_time,
            end_time=reservation.end_time,
            attendee_count=reservation.attendee_count,
            purpose=reservation.purpose,
            status=ReservationStatus(reservation.status),
            created_at=reservation.created_at,
            updated_at=reservation.updated_at,
            logs=logs,
        )


class ReservationManageListItemResponse(ReservationListItemResponse):
    user_id: str
    username: str
    user_nickname: str

    @classmethod
    def of_manage(
        cls,
        reservation: Reservation,
        *,
        lab: Lab,
        user: UserAccount,
    ) -> Self:
        return cls(
            id=str(reservation.id),
            lab_id=str(reservation.lab_id),
            lab_name=lab.name,
            lab_location=lab.location,
            start_time=reservation.start_time,
            end_time=reservation.end_time,
            attendee_count=reservation.attendee_count,
            purpose=reservation.purpose,
            status=ReservationStatus(reservation.status),
            created_at=reservation.created_at,
            updated_at=reservation.updated_at,
            user_id=str(user.id),
            username=user.username,
            user_nickname=user.nickname,
        )


class ReservationManageDetailResponse(ReservationManageListItemResponse):
    user_phone: str | None = None
    user_email: str | None = None
    logs: list[ReservationLogItem]

    @classmethod
    def of_manage_detail(
        cls,
        reservation: Reservation,
        *,
        lab: Lab,
        user: UserAccount,
        logs: list[ReservationLogItem],
    ) -> Self:
        return cls(
            id=str(reservation.id),
            lab_id=str(reservation.lab_id),
            lab_name=lab.name,
            lab_location=lab.location,
            start_time=reservation.start_time,
            end_time=reservation.end_time,
            attendee_count=reservation.attendee_count,
            purpose=reservation.purpose,
            status=ReservationStatus(reservation.status),
            created_at=reservation.created_at,
            updated_at=reservation.updated_at,
            user_id=str(user.id),
            username=user.username,
            user_nickname=user.nickname,
            user_phone=user.phone,
            user_email=user.email,
            logs=logs,
        )
