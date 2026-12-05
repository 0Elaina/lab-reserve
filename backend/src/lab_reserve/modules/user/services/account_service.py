import logging
from collections.abc import Sequence

from fastapi import UploadFile
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession

from lab_reserve.common.auth.enums import AccountType, is_role_allowed
from lab_reserve.common.utils.time_utils import utc_now
from lab_reserve.common.web.exception import BusinessException
from lab_reserve.common.web.pagination import PageQuery, PageResult, map_page
from lab_reserve.core.security import hash_password, verify_password
from lab_reserve.core.storage import FileCategory, FileStorageError, file_storage
from lab_reserve.modules.user.constants import AccountApiCode
from lab_reserve.modules.user.enums import AccountStatus
from lab_reserve.modules.user.models import UserAccount
from lab_reserve.modules.user.repos.account_repo import AccountRepo
from lab_reserve.modules.user.repos.auth_session_repo import AuthSessionRepo
from lab_reserve.modules.user.schemas.account import (
    AccountResponse,
    ChangePasswordRequest,
    CreateAccountRequest,
    UpdateAccountProfileRequest,
)

logger = logging.getLogger(__name__)


class AccountService:
    def __init__(
        self,
        session: AsyncSession,
        account_repo: AccountRepo,
        auth_session_repo: AuthSessionRepo,
    ) -> None:
        self._session = session
        self._account_repo = account_repo
        self._auth_session_repo = auth_session_repo

    async def _get_active_account(self, account_id: int) -> UserAccount:
        # 查询并确认目标账号存在且处于启用状态
        account = await self._account_repo.get_by_id(account_id)
        if account is None:
            logger.warning("查询账号失败 账号不存在 account_id=%s", account_id)
            raise BusinessException(AccountApiCode.ACCOUNT_NOT_FOUND)

        if account.status != AccountStatus.ACTIVE.value:
            logger.warning("拦截已禁用账号操作 account_id=%s", account.id)
            raise BusinessException(AccountApiCode.ACCOUNT_DISABLED)

        return account

    async def update_accounts_status(
        self,
        operator_id: int,
        account_ids: Sequence[int],
        status: AccountStatus,
    ) -> int:
        # 统一处理单条与批量状态变更 先查询清洗再跳过无需写入的记录
        if operator_id in account_ids and status is AccountStatus.DISABLED:
            logger.warning("拦截禁用自身账号操作 operator_id=%s", operator_id)
            raise BusinessException(AccountApiCode.CANNOT_MODIFY_SELF_STATUS)

        accounts = await self._account_repo.list_by_ids(account_ids)
        target_ids = [item.id for item in accounts if item.status != status.value]
        if not target_ids:
            logger.info(
                "账号状态更新无变更 已跳过写入 operator_id=%s status=%s",
                operator_id,
                status.value,
            )
            return 0

        now = utc_now()
        affected_count = await self._account_repo.update_status_by_ids(target_ids, status, now)
        if status is AccountStatus.DISABLED and affected_count > 0:
            await self._auth_session_repo.revoke_all_by_accounts(target_ids, now)

        await self._session.commit()
        # 失效会话缓存 防止同请求内后续读取拿到更新前的旧状态
        self._session.expire_all()
        logger.info(
            "更新账号状态成功 operator_id=%s status=%s affected=%s",
            operator_id,
            status.value,
            affected_count,
        )
        return affected_count

    async def get_profile(self, account_id: int) -> AccountResponse:
        account = await self._get_active_account(account_id)
        return AccountResponse.of(account)

    async def update_profile(
        self,
        account_id: int,
        payload: UpdateAccountProfileRequest,
    ) -> AccountResponse:
        # 按显式传入字段局部更新当前账号资料
        account = await self._get_active_account(account_id)
        fields = payload.model_fields_set

        if "nickname" in fields and payload.nickname is not None:
            account.nickname = payload.nickname
        if "email" in fields:
            account.email = str(payload.email) if payload.email is not None else None
        if "phone" in fields:
            account.phone = payload.phone

        await self._session.commit()
        await self._session.refresh(account)
        logger.info("更新个人账号资料成功 account_id=%s", account.id)
        return AccountResponse.of(account)

    async def update_avatar(self, account_id: int, file: UploadFile) -> AccountResponse:
        # 保存新头像并更新账号记录 提交成功后再清理旧头像文件
        account = await self._get_active_account(account_id)
        old_avatar = account.avatar
        stored = await file_storage.save(file, category=FileCategory.IMAGE, subdir="avatars")

        try:
            account.avatar = stored.url
            await self._session.commit()
            await self._session.refresh(account)
        except Exception:
            await self._session.rollback()
            file_storage.delete(stored.key)
            raise

        if old_avatar and old_avatar != stored.url:
            try:
                file_storage.delete(old_avatar)
            except FileStorageError:
                logger.warning(
                    "跳过清理非托管旧头像路径 account_id=%s avatar=%s",
                    account.id,
                    old_avatar,
                )

        logger.info("更新账号头像成功 account_id=%s key=%s", account.id, stored.key)
        return AccountResponse.of(account)

    async def change_password(
        self,
        account_id: int,
        payload: ChangePasswordRequest,
    ) -> None:
        # 校验原密码后更新密码哈希并吊销该账号全部认证会话
        account = await self._get_active_account(account_id)
        if not verify_password(payload.old_password, account.password_hash):
            logger.warning("修改密码失败 原密码不匹配 account_id=%s", account.id)
            raise BusinessException(AccountApiCode.INVALID_OLD_PASSWORD)

        account.password_hash = hash_password(payload.new_password)
        await self._auth_session_repo.revoke_all_by_accounts([account.id], utc_now())
        await self._session.commit()
        logger.info("修改密码并吊销全部认证会话成功 account_id=%s", account.id)

    async def list_accounts(
        self,
        page_query: PageQuery,
        *,
        keyword: str | None = None,
        account_type: AccountType | None = None,
        status: AccountStatus | None = None,
    ) -> PageResult[AccountResponse]:
        # 按筛选条件分页查询账号并转换为响应模型
        cleaned_keyword = keyword.strip() if keyword else None
        page = await self._account_repo.list_paginated(
            page_query,
            keyword=cleaned_keyword,
            account_type=account_type,
            status=status,
        )
        return map_page(page, AccountResponse.of)

    async def get_account(self, account_id: int) -> AccountResponse:
        # 查询单个账号详情 不存在时抛出业务异常
        account = await self._account_repo.get_by_id(account_id)
        if account is None:
            logger.warning("查询账号详情失败 账号不存在 account_id=%s", account_id)
            raise BusinessException(AccountApiCode.ACCOUNT_NOT_FOUND)
        return AccountResponse.of(account)

    async def create_account(
        self,
        operator_id: int,
        payload: CreateAccountRequest,
    ) -> AccountResponse:
        # 校验账号类型与角色归属关系并创建新账号
        if not is_role_allowed(payload.account_type, payload.role):
            logger.warning(
                "创建账号失败 类型与角色不匹配 account_type=%s role=%s",
                payload.account_type.value,
                payload.role.value,
            )
            raise BusinessException(AccountApiCode.INVALID_ACCOUNT_ROLE)

        existing = await self._account_repo.get_by_username(payload.username)
        if existing is not None:
            logger.warning("创建账号失败 用户名已存在 username=%s", payload.username)
            raise BusinessException(AccountApiCode.USERNAME_ALREADY_EXISTS)

        account = UserAccount(
            username=payload.username,
            password_hash=hash_password(payload.password),
            nickname=payload.nickname or payload.username,
            email=str(payload.email) if payload.email is not None else None,
            phone=payload.phone,
            account_type=payload.account_type.value,
            role=payload.role.value,
            status=AccountStatus.ACTIVE.value,
        )
        try:
            await self._account_repo.create(account)
            await self._session.commit()
            await self._session.refresh(account)
        except IntegrityError as exc:
            await self._session.rollback()
            logger.warning("创建账号并发冲突 username=%s", payload.username)
            raise BusinessException(AccountApiCode.USERNAME_ALREADY_EXISTS) from exc

        logger.info(
            "创建账号成功 operator_id=%s account_id=%s account_type=%s",
            operator_id,
            account.id,
            account.account_type,
        )
        return AccountResponse.of(account)
