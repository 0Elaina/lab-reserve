from datetime import datetime, time

from sqlalchemy import CheckConstraint, ForeignKey, Index, Integer, String, Text, Time
from sqlalchemy.orm import Mapped, mapped_column

from lab_reserve.common.utils.time_utils import utc_now
from lab_reserve.core.database import Base, UTCDateTime
from lab_reserve.modules.lab.enums import LabStatus


class LabCategory(Base):
    __tablename__ = "lab_categories"

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
        comment="主键",
    )
    name: Mapped[str] = mapped_column(
        String(64),
        nullable=False,
        unique=True,
        comment="分类名称",
    )
    description: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        default=None,
        comment="分类说明",
    )
    sort_order: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        default=0,
        server_default="0",
        comment="排序权重",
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


class Lab(Base):
    __tablename__ = "labs"
    __table_args__ = (
        CheckConstraint("capacity > 0", name="capacity_positive"),
        Index("ix_labs_category_id_status", "category_id", "status"),
        Index("ix_labs_status_capacity", "status", "capacity"),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
        comment="主键",
    )
    category_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("lab_categories.id", ondelete="RESTRICT"),
        nullable=False,
        comment="所属分类ID",
    )
    name: Mapped[str] = mapped_column(
        String(100),
        nullable=False,
        unique=True,
        comment="实验室名称",
    )
    location: Mapped[str] = mapped_column(
        String(128),
        nullable=False,
        comment="实验室位置",
    )
    capacity: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        comment="容纳人数",
    )
    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
        default=None,
        comment="实验室简介",
    )
    cover_key: Mapped[str | None] = mapped_column(
        String(255),
        nullable=True,
        default=None,
        comment="封面图对象键",
    )
    status: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        default=LabStatus.AVAILABLE.value,
        server_default=LabStatus.AVAILABLE.value,
        comment="实验室状态",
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


class LabOpenHour(Base):
    __tablename__ = "lab_open_hours"
    __table_args__ = (
        CheckConstraint("day_of_week >= 1 AND day_of_week <= 7", name="day_of_week_range"),
        CheckConstraint("open_time < close_time", name="time_range"),
        Index("ix_lab_open_hours_lab_id_day_of_week", "lab_id", "day_of_week", "open_time"),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
        comment="主键",
    )
    lab_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("labs.id", ondelete="CASCADE"),
        nullable=False,
        comment="所属实验室ID",
    )
    day_of_week: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        comment="星期(1-7对应周一至周日)",
    )
    open_time: Mapped[time] = mapped_column(
        Time,
        nullable=False,
        comment="开始开放时间",
    )
    close_time: Mapped[time] = mapped_column(
        Time,
        nullable=False,
        comment="结束开放时间",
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
