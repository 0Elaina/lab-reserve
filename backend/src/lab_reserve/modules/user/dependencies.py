from lab_reserve.core.database import SessionDep
from lab_reserve.modules.user.services.profile_service import UserProfileService
from lab_reserve.modules.user.services.user_service import UserService


def get_user_profile_service(session: SessionDep) -> UserProfileService:
    return UserProfileService(session)


def get_user_service(session: SessionDep) -> UserService:
    return UserService(session)
