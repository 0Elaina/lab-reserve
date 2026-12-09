from datetime import datetime

from sqlalchemy import Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from lab_reserve.common.utils.time_utils import utc_now
from lab_reserve.core.database import Base, UTCDateTime
from lab_reserve.modules.user.enums import AccountStatus


class UserAccount(Base):
    __tablename__ = "user_accounts"
    __table_args__ = (Index("ix_user_accounts_account_type_status", "account_type", "status"),)

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
        comment="主键",
    )
    username: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        unique=True,
        comment="登录用户名",
    )
    password_hash: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        comment="密码哈希",
    )
    nickname: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        comment="用户昵称",
    )
    avatar_key: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        default=None,
        comment="头像对象键",
    )
    email: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        default=None,
        comment="联系邮箱",
    )
    phone: Mapped[str | None] = mapped_column(
        String(32),
        nullable=True,
        default=None,
        comment="联系电话",
    )
    account_type: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        comment="账号大类",
    )
    role: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        comment="权限角色",
    )
    status: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        default=AccountStatus.ACTIVE.value,
        server_default=AccountStatus.ACTIVE.value,
        comment="账号状态",
    )
    last_login_at: Mapped[datetime | None] = mapped_column(
        UTCDateTime(),
        nullable=True,
        default=None,
        comment="最近登录时间",
    )
    created_at: Mapped[datetime] = mapped_column(
        UTCDateTime(),
        nullable=False,
        default=utc_now,
        comment="创建时间",
    )
    updated_at: Mapped[datetime] = mapped_column(
        UTCDateTime(),
        nullable=False,
        default=utc_now,
        onupdate=utc_now,
        comment="更新时间",
    )
