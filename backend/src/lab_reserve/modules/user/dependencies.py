from lab_reserve.core.database import SessionDep
from lab_reserve.modules.user.services.profile_service import UserProfileService


def get_user_profile_service(session: SessionDep) -> UserProfileService:
    return UserProfileService(session)
