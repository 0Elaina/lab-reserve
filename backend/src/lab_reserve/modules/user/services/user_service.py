from sqlalchemy.ext.asyncio import AsyncSession

from lab_reserve.common.enums import AccountType
from lab_reserve.common.exception import BusinessException
from lab_reserve.common.pagination import PageResult, paginate_query
from lab_reserve.core.security import hash_password_async
from lab_reserve.modules.auth.services.session_service import AuthSessionService
from lab_reserve.modules.user.constants import UserApiCode
from lab_reserve.modules.user.enums import AccountStatus
from lab_reserve.modules.user.models import UserAccount
from lab_reserve.modules.user.repository import UserAccountRepository
from lab_reserve.modules.user.schemas import (
    ResetUserPasswordRequest,
    UpdateUserStatusRequest,
    UserListQuery,
    UserProfileResponse,
)


class UserService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._user_account_repo = UserAccountRepository(session)
        self._auth_session_service = AuthSessionService(session)

    async def _get_user(self, user_id: int) -> UserAccount:
        """获取用户账号并在不存在时抛出异常"""
        account = await self._user_account_repo.get_by_id_and_type(user_id, AccountType.USER)
        if account is None:
            raise BusinessException(UserApiCode.USER_NOT_FOUND)
        return account

    async def list_users(self, query: UserListQuery) -> PageResult[UserProfileResponse]:
        """分页查询用户列表"""

        # 构建用户筛选查询语句
        stmt = self._user_account_repo.build_list_query(
            account_type=AccountType.USER,
            keyword=query.keyword,
            status=query.status,
        )
        # 执行分页并转换为响应模型
        return await paginate_query(
            self._session,
            stmt,
            query,
            transformer=lambda items: [UserProfileResponse.of(item) for item in items],
        )

    async def get_user(self, user_id: int) -> UserProfileResponse:
        """获取指定用户详情"""
        account = await self._get_user(user_id)
        return UserProfileResponse.of(account)

    async def update_status(self, user_id: int, request: UpdateUserStatusRequest) -> None:
        """更新用户账号状态"""

        account = await self._get_user(user_id)
        account.status = request.status
        # 禁用账号时吊销其全部登录会话
        if request.status == AccountStatus.DISABLED:
            await self._auth_session_service.revoke_all_for_account(account.id)
        await self._session.commit()

    async def reset_password(self, user_id: int, request: ResetUserPasswordRequest) -> None:
        """重置用户密码并使其现有会话失效"""

        account = await self._get_user(user_id)
        # 异步加密新密码并吊销全部登录会话
        account.password_hash = await hash_password_async(request.new_password)
        await self._auth_session_service.revoke_all_for_account(account.id)
        await self._session.commit()
