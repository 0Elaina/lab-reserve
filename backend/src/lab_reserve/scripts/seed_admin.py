import asyncio
import re
import sys

from lab_reserve.common.constants import PasswordRule, UsernameRule
from lab_reserve.common.enums import AccountRole, AccountType
from lab_reserve.core.config import settings
from lab_reserve.core.database import async_session_factory, engine
from lab_reserve.core.security import hash_password
from lab_reserve.modules.user.enums import AccountStatus
from lab_reserve.modules.user.models import UserAccount
from lab_reserve.modules.user.repository import UserAccountRepository


async def seed_admin() -> None:
    username = settings.INIT_ADMIN_USERNAME.strip()
    password = settings.INIT_ADMIN_PASSWORD

    if not username:
        raise ValueError("INIT_ADMIN_USERNAME 不能为空")
    if (
        not (UsernameRule.MIN_LENGTH <= len(username) <= UsernameRule.MAX_LENGTH)
        or re.fullmatch(UsernameRule.PATTERN, username) is None
    ):
        raise ValueError(
            f"INIT_ADMIN_USERNAME 须为 {UsernameRule.MIN_LENGTH}~{UsernameRule.MAX_LENGTH} "
            "位英文字母、数字或 _.- 组合"
        )
    if not password:
        raise ValueError("INIT_ADMIN_PASSWORD 不能为空, 请先在 .env 中配置")
    if (
        not (PasswordRule.MIN_LENGTH <= len(password) <= PasswordRule.MAX_LENGTH)
        or re.fullmatch(PasswordRule.PATTERN, password) is None
    ):
        raise ValueError(
            f"INIT_ADMIN_PASSWORD 须为 {PasswordRule.MIN_LENGTH}~{PasswordRule.MAX_LENGTH} "
            "位可打印 ASCII 字符"
        )

    async with async_session_factory() as session:
        repo = UserAccountRepository(session)
        existing = await repo.get_by_username(username)
        if existing is not None:
            if existing.account_type == AccountType.ADMIN.value:
                print(f"初始管理员账号 '{username}' 已存在, 跳过初始化")
                return
            raise RuntimeError(f"用户名 '{username}' 已被非管理员账号占用, 无法初始化管理员")

        admin = UserAccount(
            username=username,
            password_hash=hash_password(password),
            nickname=username,
            account_type=AccountType.ADMIN.value,
            role=AccountRole.ADMIN.value,
            status=AccountStatus.ACTIVE.value,
        )
        await repo.create(admin)
        await session.commit()
        print(f"初始管理员账号 '{username}' 创建成功")


async def _run() -> None:
    try:
        await seed_admin()
    finally:
        await engine.dispose()


def main() -> None:
    try:
        asyncio.run(_run())
    except (ValueError, RuntimeError) as exc:
        print(f"初始化失败: {exc}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
