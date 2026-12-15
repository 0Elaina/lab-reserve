from pydantic import BaseModel, ConfigDict, Field, PositiveInt, field_validator


def _empty_to_none(value: str | None) -> str | None:
    if value is None or value == "":
        return None
    return value


class CancelReservationRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    reason: str | None = Field(default=None, max_length=200)

    @field_validator("reason")
    @classmethod
    def _normalize_reason(cls, value: str | None) -> str | None:
        return _empty_to_none(value)


class AdminCancelReservationRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    reason: str = Field(min_length=1, max_length=200)


class ApproveReservationRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    remark: str | None = Field(default=None, max_length=200)

    @field_validator("remark")
    @classmethod
    def _normalize_remark(cls, value: str | None) -> str | None:
        return _empty_to_none(value)


class RejectReservationRequest(BaseModel):
    model_config = ConfigDict(str_strip_whitespace=True)

    remark: str = Field(min_length=1, max_length=200)


class BatchApproveReservationRequest(ApproveReservationRequest):
    ids: list[PositiveInt] = Field(min_length=1, max_length=100)


class BatchRejectReservationRequest(RejectReservationRequest):
    ids: list[PositiveInt] = Field(min_length=1, max_length=100)
