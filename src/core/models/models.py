import datetime
import uuid as uuid_pkg
from typing import List, Optional

from sqlalchemy import (
    Boolean,
    Date,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    PrimaryKeyConstraint,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship

from src.core.models.types import StringListType


class Base(DeclarativeBase):
    pass


class UserModel(Base):
    __tablename__ = "users"

    id: Mapped[str] = mapped_column(String(50), primary_key=True, default=lambda: str(uuid_pkg.uuid4()))
    phone: Mapped[str] = mapped_column(String(32), nullable=False)
    user_name: Mapped[str] = mapped_column(String)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    otp: Mapped[str] = mapped_column(String(4))
    user_id_recommendation: Mapped[str] = mapped_column(String(50))
    invited_by_user_id: Mapped[str] = mapped_column(String(50))
    invitation_link: Mapped[str] = mapped_column(Text)
    memo: Mapped[str] = mapped_column(String)
    created_by: Mapped[str] = mapped_column(String(50))
    last_login: Mapped[datetime.datetime] = mapped_column(DateTime)
    member_status: Mapped[str] = mapped_column(String(20))
    join_method: Mapped[str] = mapped_column(Text)
    deleted_at: Mapped[datetime.datetime] = mapped_column(DateTime)
    registered_at: Mapped[datetime.datetime] = mapped_column(DateTime)
    changed_status_at: Mapped[datetime.datetime] = mapped_column(DateTime)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, default=datetime.datetime.now(datetime.timezone.utc))
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime, default=datetime.datetime.now(datetime.timezone.utc), onupdate=datetime.datetime.now(datetime.timezone.utc)
    )
    user_tenants: Mapped[List["UserTenantModel"]] = relationship(back_populates="user")


class UserTenantModel(Base):
    __tablename__ = "user_tenants"

    user_id: Mapped[str] = mapped_column(String(50), ForeignKey("users.id"))
    tenant_id: Mapped[str] = mapped_column(String(50), ForeignKey("tenants.id"))
    role_id: Mapped[str] = mapped_column(String(50), ForeignKey("roles.id"), nullable=False)
    date_of_birth: Mapped[datetime.date] = mapped_column(Date)
    gender: Mapped[str] = mapped_column(String)
    height: Mapped[float] = mapped_column(Float)
    weight: Mapped[float] = mapped_column(Float)
    is_changed: Mapped[bool] = mapped_column(Boolean, default=False)

    user: Mapped["UserModel"] = relationship(back_populates="user_tenants")
    tenant: Mapped["TenantModel"] = relationship(back_populates="user_tenants")
    role: Mapped["RoleModel"] = relationship(back_populates="user_tenants")

    __table_args__ = (PrimaryKeyConstraint("user_id", "tenant_id"),)


class TenantModel(Base):
    __tablename__ = "tenants"

    id: Mapped[str] = mapped_column(String(50), primary_key=True, default=lambda: str(uuid_pkg.uuid4()))
    name: Mapped[str] = mapped_column(String)
    api_key: Mapped[str] = mapped_column(String(50))
    parent_id: Mapped[str] = mapped_column(String(50))

    user_tenants: Mapped[List["UserTenantModel"]] = relationship(back_populates="tenant")


class RoleModel(Base):
    __tablename__ = "roles"

    id: Mapped[str] = mapped_column(String(50), primary_key=True)
    name: Mapped[str] = mapped_column(String)
    description: Mapped[str] = mapped_column(Text)

    user_tenants: Mapped[List["UserTenantModel"]] = relationship(back_populates="role")
    permissions: Mapped[List["PermissionModel"]] = relationship(back_populates="role")


class PermissionModel(Base):
    __tablename__ = "permissions"

    id: Mapped[str] = mapped_column(String(50), primary_key=True, default=lambda: str(uuid_pkg.uuid4()))
    feature: Mapped[str] = mapped_column(String, nullable=False)
    action: Mapped[str] = mapped_column(String, nullable=False)
    role_id: Mapped[str] = mapped_column(String(50), ForeignKey("roles.id"), nullable=False)
    description: Mapped[str] = mapped_column(Text)
    label: Mapped[str] = mapped_column(Text)
    belong_to: Mapped[str] = mapped_column(String, nullable=False)

    role: Mapped["RoleModel"] = relationship(back_populates="permissions")
    user_tenant_permissions: Mapped[List["UserTenantPermissionModel"]] = relationship(back_populates="permission")

    __table_args__ = (UniqueConstraint("feature", "action", "role_id"),)


class UserTenantPermissionModel(Base):
    __tablename__ = "user_tenant_permissions"

    user_id: Mapped[str] = mapped_column(String(50), nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(50), nullable=False)
    permission_id: Mapped[str] = mapped_column(String(50), ForeignKey("permissions.id"), nullable=False)

    permission: Mapped["PermissionModel"] = relationship(back_populates="user_tenant_permissions")

    __table_args__ = (PrimaryKeyConstraint("user_id", "tenant_id", "permission_id"),)


class RoutineModel(Base):
    __tablename__ = "routines"

    uuid: Mapped[str] = mapped_column(String(50), primary_key=True, default=lambda: str(uuid_pkg.uuid4()))
    uuid_wrs: Mapped[str] = mapped_column(String(50), nullable=True)
    user_id: Mapped[str] = mapped_column(String(50), nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(50), nullable=False)
    performances: Mapped[list[str]] = mapped_column(StringListType(String), nullable=True)
    thumbnail: Mapped[str] = mapped_column(String, nullable=True)
    duration: Mapped[int] = mapped_column(Integer, nullable=True)
    equipments: Mapped[list[str]] = mapped_column(StringListType(String), nullable=True)
    body_parts: Mapped[list[str]] = mapped_column(StringListType(String), nullable=True)
    feedback_difficulty_level: Mapped[str] = mapped_column(String(10), nullable=True)
    feedback_reason: Mapped[str] = mapped_column(String, nullable=True)
    routine_ref_uuid: Mapped[str] = mapped_column(String(50), nullable=True)
    division_type: Mapped[str] = mapped_column(String(50), nullable=True)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, default=datetime.datetime.now(datetime.timezone.utc))
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime, default=datetime.datetime.now(datetime.timezone.utc), onupdate=datetime.datetime.now(datetime.timezone.utc)
    )


class WorkoutModel(Base):
    __tablename__ = "workouts"

    uuid: Mapped[str] = mapped_column(String(50), primary_key=True, default=lambda: str(uuid_pkg.uuid4()))
    uuid_wrs: Mapped[str] = mapped_column(String(50), nullable=False)
    user_id: Mapped[str] = mapped_column(String(50), nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(50), nullable=False)
    routine_id: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    progress_duration: Mapped[int] = mapped_column(Integer, nullable=False)
    thumbnail: Mapped[str] = mapped_column(String, nullable=True)
    duration: Mapped[int] = mapped_column(Integer, nullable=True)
    performances: Mapped[str] = mapped_column(Text, nullable=True)
    body_parts: Mapped[str] = mapped_column(Text, nullable=True)
    equipments: Mapped[str] = mapped_column(Text, nullable=True)
    is_done: Mapped[bool] = mapped_column(Boolean, default=False)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, default=datetime.datetime.now(datetime.timezone.utc))
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime, default=datetime.datetime.now(datetime.timezone.utc), onupdate=datetime.datetime.now(datetime.timezone.utc)
    )


class UserTreatmentModel(Base):
    __tablename__ = "user_treatments"

    uuid: Mapped[str] = mapped_column(String(50), primary_key=True, default=lambda: str(uuid_pkg.uuid4()))
    user_id: Mapped[str] = mapped_column(String(50), nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(50), nullable=False)
    treatment_uuid: Mapped[str] = mapped_column(String(50))
    treatment_name: Mapped[str] = mapped_column(String(100), nullable=False)
    occurrence_date: Mapped[datetime.date] = mapped_column(Date)
    applied_at: Mapped[datetime.datetime] = mapped_column(DateTime)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, default=datetime.datetime.now(datetime.timezone.utc))
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime, default=datetime.datetime.now(datetime.timezone.utc), onupdate=datetime.datetime.now(datetime.timezone.utc)
    )


class UserStepModel(Base):
    __tablename__ = "user_steps"

    uuid: Mapped[str] = mapped_column(String(50), primary_key=True, default=lambda: str(uuid_pkg.uuid4()))
    user_id: Mapped[str] = mapped_column(String(50), nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(50), nullable=False)
    step_count: Mapped[int] = mapped_column(Integer)
    start_at: Mapped[datetime.datetime] = mapped_column(DateTime)
    end_at: Mapped[datetime.datetime] = mapped_column(DateTime)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, default=datetime.datetime.now(datetime.timezone.utc))
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime, default=datetime.datetime.now(datetime.timezone.utc), onupdate=datetime.datetime.now(datetime.timezone.utc)
    )


class HealthHistoryModel(Base):
    __tablename__ = "health_history"

    uuid: Mapped[str] = mapped_column(String(50), primary_key=True, default=lambda: str(uuid_pkg.uuid4()))
    user_id: Mapped[str] = mapped_column(String(50), nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(50), nullable=False)
    metric_primary: Mapped[float] = mapped_column(Float)
    metric_secondary: Mapped[float] = mapped_column(Float)
    type: Mapped[str] = mapped_column(String(20), nullable=False)
    month: Mapped[str] = mapped_column(String(20), nullable=False)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, default=datetime.datetime.now(datetime.timezone.utc))
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime, default=datetime.datetime.now(datetime.timezone.utc), onupdate=datetime.datetime.now(datetime.timezone.utc)
    )


class UserBodyScore(Base):
    __tablename__ = "user_body_scores"

    uuid: Mapped[str] = mapped_column(String(50), primary_key=True, default=lambda: str(uuid_pkg.uuid4()))
    user_id: Mapped[str] = mapped_column(String(50), nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(50), nullable=False)
    type: Mapped[str] = mapped_column(String(20), nullable=False)
    start_date: Mapped[datetime.date] = mapped_column(Date, nullable=False)
    score: Mapped[float] = mapped_column(Float)
    attributes: Mapped[str] = mapped_column(Text, nullable=True)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, default=datetime.datetime.now(datetime.timezone.utc))
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime, default=datetime.datetime.now(datetime.timezone.utc), onupdate=datetime.datetime.now(datetime.timezone.utc)
    )

    __table_args__ = (UniqueConstraint("user_id", "tenant_id", "type", "start_date"),)


class AccessLogModel(Base):
    __tablename__ = "access_log"

    uuid: Mapped[str] = mapped_column(String(50), primary_key=True, default=lambda: str(uuid_pkg.uuid4()))
    user_id: Mapped[str] = mapped_column(String(50), nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(50), nullable=False)
    app_os: Mapped[str] = mapped_column(Text)
    app_version: Mapped[str] = mapped_column(Text)
    app_model: Mapped[str] = mapped_column(Text)
    country_code: Mapped[str] = mapped_column(String(10))
    time_zone: Mapped[str] = mapped_column(String(20))
    start_at: Mapped[datetime.datetime] = mapped_column(DateTime)
    end_at: Mapped[datetime.datetime] = mapped_column(DateTime)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, default=datetime.datetime.now(datetime.timezone.utc))
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime, default=datetime.datetime.now(datetime.timezone.utc), onupdate=datetime.datetime.now(datetime.timezone.utc)
    )


class InquiryModel(Base):
    __tablename__ = "inquiry"

    uuid: Mapped[str] = mapped_column(String(50), primary_key=True, default=lambda: str(uuid_pkg.uuid4()))
    inquiry_number: Mapped[str] = mapped_column(String(20), nullable=False)
    user_id: Mapped[str] = mapped_column(String(50), nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(50), nullable=False)
    question: Mapped[str] = mapped_column(Text)
    answer: Mapped[str] = mapped_column(Text)
    state: Mapped[str] = mapped_column(String(20))
    status: Mapped[str] = mapped_column(String(20))
    pic: Mapped[str] = mapped_column(String(50))
    response_at: Mapped[datetime.datetime] = mapped_column(DateTime)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, default=datetime.datetime.now(datetime.timezone.utc))
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime, default=datetime.datetime.now(datetime.timezone.utc), onupdate=datetime.datetime.now(datetime.timezone.utc)
    )

    __table_args__ = (UniqueConstraint("inquiry_number", "user_id", "tenant_id"),)


class RoutineActivityModel(Base):
    __tablename__ = "routines_activity"

    uuid: Mapped[str] = mapped_column(String(50), primary_key=True, default=lambda: str(uuid_pkg.uuid4()))
    uuid_wrs: Mapped[str] = mapped_column(String(50), nullable=True)
    user_id: Mapped[str] = mapped_column(String(50), nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(50), nullable=False)
    performances: Mapped[list[str]] = mapped_column(StringListType(String), nullable=True)
    thumbnail: Mapped[str] = mapped_column(String, nullable=True)
    duration: Mapped[int] = mapped_column(Integer, nullable=True)
    equipments: Mapped[list[str]] = mapped_column(StringListType(String), nullable=True)
    body_parts: Mapped[list[str]] = mapped_column(StringListType(String), nullable=True)
    feedback_difficulty_level: Mapped[str] = mapped_column(String(10), nullable=True)
    feedback_reason: Mapped[str] = mapped_column(String, nullable=True)
    routine_ref_uuid: Mapped[str] = mapped_column(String(50), nullable=True)
    division_type: Mapped[str] = mapped_column(String(50), nullable=True)
    workout_session_id: Mapped[str] = mapped_column(String(50), nullable=True)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, default=datetime.datetime.now(datetime.timezone.utc))
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime, default=datetime.datetime.now(datetime.timezone.utc), onupdate=datetime.datetime.now(datetime.timezone.utc)
    )


class WorkoutActivityModel(Base):
    __tablename__ = "workouts_activity"

    uuid: Mapped[str] = mapped_column(String(50), primary_key=True, default=lambda: str(uuid_pkg.uuid4()))
    uuid_wrs: Mapped[str] = mapped_column(String(50), nullable=False)
    user_id: Mapped[str] = mapped_column(String(50), nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(50), nullable=False)
    routine_id: Mapped[Optional[str]] = mapped_column(String(50), nullable=True)
    progress_duration: Mapped[int] = mapped_column(Integer, nullable=False)
    thumbnail: Mapped[str] = mapped_column(String, nullable=True)
    duration: Mapped[int] = mapped_column(Integer, nullable=True)
    performances: Mapped[str] = mapped_column(Text, nullable=True)
    body_parts: Mapped[str] = mapped_column(Text, nullable=True)
    equipments: Mapped[str] = mapped_column(Text, nullable=True)
    is_done: Mapped[bool] = mapped_column(Boolean, default=False)
    workout_session_id: Mapped[str] = mapped_column(String(50), nullable=True)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, default=datetime.datetime.now(datetime.timezone.utc))
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime, default=datetime.datetime.now(datetime.timezone.utc), onupdate=datetime.datetime.now(datetime.timezone.utc)
    )


class NoticeModel(Base):
    __tablename__ = "notices"

    uuid: Mapped[str] = mapped_column(String(50), primary_key=True, default=lambda: str(uuid_pkg.uuid4()))
    type: Mapped[str] = mapped_column(String(20), nullable=False)  # 'NOTICE', 'ISSUE_MAINTENANCE', 'EVENT'
    title: Mapped[str] = mapped_column(Text)
    content: Mapped[str] = mapped_column(Text)
    content_type: Mapped[str] = mapped_column(String(20))
    posting_start_at: Mapped[datetime.datetime] = mapped_column(DateTime)
    posting_end_at: Mapped[datetime.datetime] = mapped_column(DateTime)
    status: Mapped[str] = mapped_column(String(20))
    is_displayed: Mapped[bool] = mapped_column(Boolean, default=False)
    is_pushed: Mapped[bool] = mapped_column(Boolean, default=False)
    created_by: Mapped[str] = mapped_column(String(50))
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, default=datetime.datetime.now(datetime.timezone.utc))
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime, default=datetime.datetime.now(datetime.timezone.utc), onupdate=datetime.datetime.now(datetime.timezone.utc)
    )
    is_publish_representative_image: Mapped[bool] = mapped_column(Boolean, default=False)


class NoticeImage(Base):
    __tablename__ = "notice_images"
    uuid: Mapped[str] = mapped_column(String(50), primary_key=True, default=lambda: str(uuid_pkg.uuid4()))
    notice: Mapped[str] = mapped_column(String(50))
    url: Mapped[str] = mapped_column(Text)
    file_name: Mapped[str] = mapped_column(Text)
    file_size: Mapped[int] = mapped_column(Integer)
    is_representative_image: Mapped[bool] = mapped_column(Boolean, default=False)
    created_by: Mapped[str] = mapped_column(String(50))
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, default=datetime.datetime.now(datetime.timezone.utc))
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime, default=datetime.datetime.now(datetime.timezone.utc), onupdate=datetime.datetime.now(datetime.timezone.utc)
    )


class UserNotificationModel(Base):
    __tablename__ = "user_notifications"

    uuid: Mapped[str] = mapped_column(String(50), primary_key=True, default=lambda: str(uuid_pkg.uuid4()))
    user_id: Mapped[str] = mapped_column(String(50), nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(50), nullable=False)
    notice_uuid: Mapped[str] = mapped_column(String(50))
    notice_type: Mapped[str] = mapped_column(
        String(20)
    )  # 'WORKOUT_EXERCISE', 'WORKOUT_STEPS', 'NOTICE', 'ISSUE_MAINTENANCE', 'EVENT'
    title: Mapped[str] = mapped_column(String(255))
    content: Mapped[str] = mapped_column(Text)
    content_type: Mapped[str] = mapped_column(String(20))
    push_sent_at: Mapped[datetime.datetime] = mapped_column(DateTime)
    status_user: Mapped[str] = mapped_column(String(20))  # 'UNREAD', 'READ'
    status_fcm: Mapped[bool] = mapped_column(Boolean, default=True)

    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, default=datetime.datetime.now(datetime.timezone.utc))
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime, default=datetime.datetime.now(datetime.timezone.utc), onupdate=datetime.datetime.now(datetime.timezone.utc)
    )


class UserDeviceModel(Base):
    __tablename__ = "user_devices"

    uuid: Mapped[str] = mapped_column(String(50), primary_key=True, default=lambda: str(uuid_pkg.uuid4()))
    user_id: Mapped[str] = mapped_column(String(50), nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(50), nullable=False)
    device_token: Mapped[str] = mapped_column(Text)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, default=datetime.datetime.now(datetime.timezone.utc))
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime, default=datetime.datetime.now(datetime.timezone.utc), onupdate=datetime.datetime.now(datetime.timezone.utc)
    )

    __table_args__ = (UniqueConstraint("device_token"),)


class FaqManagementModel(Base):
    __tablename__ = "faq_management"

    uuid: Mapped[str] = mapped_column(String(50), primary_key=True, default=lambda: str(uuid_pkg.uuid4()))
    category: Mapped[str] = mapped_column(String(20))
    question: Mapped[str] = mapped_column(Text)
    answer: Mapped[str] = mapped_column(Text)
    position: Mapped[int] = mapped_column(Integer)
    is_displayed: Mapped[bool] = mapped_column(Boolean, default=False)
    created_by: Mapped[str] = mapped_column(String(50))
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, default=datetime.datetime.now(datetime.timezone.utc))
    updated_at: Mapped[datetime.datetime] = mapped_column(DateTime, default=datetime.datetime.now(datetime.timezone.utc))


class UserStepDailyModel(Base):
    __tablename__ = "user_steps_daily"

    uuid: Mapped[str] = mapped_column(String(50), primary_key=True, default=lambda: str(uuid_pkg.uuid4()))
    user_id: Mapped[str] = mapped_column(String(50), nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(50), nullable=False)
    start_date: Mapped[datetime.date] = mapped_column(Date, nullable=False)
    total_steps: Mapped[int] = mapped_column(Integer)
    total_time: Mapped[int] = mapped_column(Integer)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, default=datetime.datetime.now(datetime.timezone.utc))
    updated_at: Mapped[datetime.datetime] = mapped_column(
        DateTime, default=datetime.datetime.now(datetime.timezone.utc), onupdate=datetime.datetime.now(datetime.timezone.utc)
    )

    __table_args__ = (UniqueConstraint("user_id", "tenant_id", "start_date"),)
