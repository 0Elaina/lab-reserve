from datetime import datetime

from sqlalchemy import CheckConstraint, ForeignKey, Index, Integer, String
from sqlalchemy.orm import Mapped, mapped_column

from lab_reserve.common.utils.time_utils import utc_now
from lab_reserve.core.database import Base, UTCDateTime
from lab_reserve.modules.reservation.enums import ReservationStatus


class Reservation(Base):
    __tablename__ = "reservations"
    __table_args__ = (
        CheckConstraint("start_time < end_time", name="time_range"),
        CheckConstraint("attendee_count > 0", name="attendee_count_positive"),
        Index("ix_reservations_lab_id_status_time", "lab_id", "status", "start_time", "end_time"),
        Index("ix_reservations_user_id_status_end_time", "user_id", "status", "end_time"),
        Index("ix_reservations_status_start_time", "status", "start_time"),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
        comment="主键",
    )
    lab_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("labs.id", ondelete="RESTRICT"),
        nullable=False,
        comment="所属实验室ID",
    )
    user_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("user_accounts.id", ondelete="RESTRICT"),
        nullable=False,
        comment="预约用户ID",
    )
    start_time: Mapped[datetime] = mapped_column(
        UTCDateTime(),
        nullable=False,
        comment="预约开始时间",
    )
    end_time: Mapped[datetime] = mapped_column(
        UTCDateTime(),
        nullable=False,
        comment="预约结束时间",
    )
    attendee_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
        comment="使用人数",
    )
    purpose: Mapped[str] = mapped_column(
        String(500),
        nullable=False,
        comment="预约用途",
    )
    status: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        default=ReservationStatus.PENDING.value,
        server_default=ReservationStatus.PENDING.value,
        comment="预约状态",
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


class ReservationLog(Base):
    __tablename__ = "reservation_logs"
    __table_args__ = (
        Index("ix_reservation_logs_reservation_id_created_at", "reservation_id", "created_at"),
    )

    id: Mapped[int] = mapped_column(
        Integer,
        primary_key=True,
        autoincrement=True,
        comment="主键",
    )
    reservation_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("reservations.id", ondelete="CASCADE"),
        nullable=False,
        comment="所属预约ID",
    )
    action: Mapped[str] = mapped_column(
        String(32),
        nullable=False,
        comment="状态变更动作",
    )
    from_status: Mapped[str | None] = mapped_column(
        String(16),
        nullable=True,
        default=None,
        comment="变更前状态",
    )
    to_status: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        comment="变更后状态",
    )
    operator_id: Mapped[int] = mapped_column(
        Integer,
        ForeignKey("user_accounts.id", ondelete="RESTRICT"),
        nullable=False,
        comment="操作人ID",
    )
    operator_type: Mapped[str] = mapped_column(
        String(16),
        nullable=False,
        comment="操作人账号大类",
    )
    remark: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
        default=None,
        comment="审核或取消备注",
    )
    created_at: Mapped[datetime] = mapped_column(
        UTCDateTime(),
        nullable=False,
        default=utc_now,
        comment="创建时间",
    )
