from typing import Annotated

from fastapi import Depends
from sqlalchemy.ext.asyncio import AsyncSession

from lab_reserve.core.database import get_db_session
from lab_reserve.modules.user.repos.account_repo import AccountRepo
from lab_reserve.modules.user.repos.auth_session_repo import AuthSessionRepo
from lab_reserve.modules.user.services.account_service import AccountService
from lab_reserve.modules.user.services.auth_service import AuthService


def get_account_repo(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> AccountRepo:
    return AccountRepo(session)


def get_auth_session_repo(
    session: Annotated[AsyncSession, Depends(get_db_session)],
) -> AuthSessionRepo:
    return AuthSessionRepo(session)


def get_auth_service(
    session: Annotated[AsyncSession, Depends(get_db_session)],
    account_repo: Annotated[AccountRepo, Depends(get_account_repo)],
    auth_session_repo: Annotated[AuthSessionRepo, Depends(get_auth_session_repo)],
) -> AuthService:
    # 组装认证服务所需的数据库会话与仓储实例
    return AuthService(
        session=session,
        account_repo=account_repo,
        auth_session_repo=auth_session_repo,
    )


def get_account_service(
    session: Annotated[AsyncSession, Depends(get_db_session)],
    account_repo: Annotated[AccountRepo, Depends(get_account_repo)],
    auth_session_repo: Annotated[AuthSessionRepo, Depends(get_auth_session_repo)],
) -> AccountService:
    # 组装账号服务所需的数据库会话与仓储实例
    return AccountService(
        session=session,
        account_repo=account_repo,
        auth_session_repo=auth_session_repo,
    )
