from lab_reserve.core.database import SessionDep
from lab_reserve.modules.auth.services.service import AuthService


def get_auth_service(session: SessionDep) -> AuthService:
    return AuthService(session)
