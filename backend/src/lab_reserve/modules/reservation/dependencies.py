from lab_reserve.core.database import SessionDep
from lab_reserve.modules.reservation.services.availability_service import LabAvailabilityService
from lab_reserve.modules.reservation.services.reservation_review_service import (
    ReservationReviewService,
)
from lab_reserve.modules.reservation.services.reservation_service import ReservationService


def get_lab_availability_service(session: SessionDep) -> LabAvailabilityService:
    return LabAvailabilityService(session)


def get_reservation_service(session: SessionDep) -> ReservationService:
    return ReservationService(session)


def get_reservation_review_service(session: SessionDep) -> ReservationReviewService:
    return ReservationReviewService(session)
