from sqlalchemy.ext.asyncio import AsyncSession

from lab_reserve.common.api_code import CommonApiCode
from lab_reserve.common.exception import BusinessException
from lab_reserve.core.storage.service import storage_service
from lab_reserve.core.storage.types import FileCategory
from lab_reserve.modules.user.constants import UserApiCode
from lab_reserve.modules.user.enums import AccountStatus
from lab_reserve.modules.user.models import UserAccount
from lab_reserve.modules.user.repository import UserAccountRepository
from lab_reserve.modules.user.schemas import (
    UpdateAvatarRequest,
    UpdateProfileRequest,
    UserProfileResponse,
)


class UserProfileService:
    def __init__(self, session: AsyncSession) -> None:
        self._session = session
        self._user_account_repo = UserAccountRepository(session)

    async def _get_active_account(self, account_id: int) -> UserAccount:
        """获取并校验处于启用状态的账号"""
        account = await self._user_account_repo.get_by_id(account_id)
        if account is None:
            raise BusinessException(CommonApiCode.UNAUTHORIZED, "登录会话无效")
        if account.status != AccountStatus.ACTIVE:
            raise BusinessException(CommonApiCode.ACCOUNT_DISABLED)
        return account

    async def get_me(self, account_id: int) -> UserProfileResponse:
        """获取当前用户的个人资料"""
        account = await self._get_active_account(account_id)
        return UserProfileResponse.of(account)

    async def update_me(self, account_id: int, request: UpdateProfileRequest) -> None:
        """更新当前用户的个人资料"""
        account = await self._get_active_account(account_id)

        # 昵称为空时回退为用户名
        account.nickname = request.nickname or account.username
        account.email = None if request.email is None else str(request.email)
        account.phone = request.phone

        await self._session.commit()

    async def update_avatar(self, account_id: int, request: UpdateAvatarRequest) -> None:
        """更新当前用户的头像"""
        account = await self._get_active_account(account_id)

        # 校验头像路径前缀及文件是否存在
        if request.avatar_key is not None:
            image_prefix = f"{FileCategory.IMAGE}/"
            if not request.avatar_key.startswith(image_prefix) or not await storage_service.exists(
                request.avatar_key
            ):
                raise BusinessException(UserApiCode.INVALID_AVATAR)
        account.avatar_key = request.avatar_key
        await self._session.commit()
