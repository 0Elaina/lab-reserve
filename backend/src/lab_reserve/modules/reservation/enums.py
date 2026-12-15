from enum import StrEnum


class ReservationStatus(StrEnum):
    PENDING = "pending"
    APPROVED = "approved"
    REJECTED = "rejected"
    CANCELLED = "cancelled"


class ReservationLogAction(StrEnum):
    SUBMIT = "submit"
    APPROVE = "approve"
    REJECT = "reject"
    CANCEL_BY_USER = "cancel_by_user"
    CANCEL_BY_ADMIN = "cancel_by_admin"
