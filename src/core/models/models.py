import datetime
from typing import List
import uuid as uuid_pkg

from sqlalchemy import (
    Integer, String, Boolean, DateTime, Text,
    ForeignKey, UniqueConstraint, Float, PrimaryKeyConstraint
)
from sqlalchemy.orm import (
    DeclarativeBase, Mapped, mapped_column, relationship
)


class Base(DeclarativeBase):
    pass



class User(Base):
    __tablename__ = 'users'

    id: Mapped[str] = mapped_column(String(50), primary_key=True, default=lambda: str(uuid_pkg.uuid4()))
    phone: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    user_name: Mapped[str] = mapped_column(String)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    otp: Mapped[str] = mapped_column(String(4))
    user_id_recommendation: Mapped[str] = mapped_column(String(50))
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, default=datetime.datetime.now)
    updated_at: Mapped[datetime.datetime] = mapped_column(DateTime, default=datetime.datetime.now, onupdate=datetime.datetime.now)
    invited_by_user_id: Mapped[str] = mapped_column(String(50))
    invitation_link: Mapped[str] = mapped_column(Text)

    user_tenants: Mapped[List["UserTenant"]] = relationship(back_populates="user")

class UserTenant(Base):
    __tablename__ = 'user_tenants'

    user_id: Mapped[str] = mapped_column(String(50), ForeignKey('users.id'))
    tenant_id: Mapped[str] = mapped_column(String(50), ForeignKey('tenants.id'))
    role_id: Mapped[str] = mapped_column(String(50), ForeignKey('roles.id'), nullable=False)
    birth_year: Mapped[int] = mapped_column(Integer)
    gender: Mapped[str] = mapped_column(String)
    height: Mapped[float] = mapped_column(Float)
    weight: Mapped[float] = mapped_column(Float)

    user: Mapped["User"] = relationship(back_populates="user_tenants")
    tenant: Mapped["Tenant"] = relationship(back_populates="user_tenants")
    role: Mapped["Role"] = relationship(back_populates="user_tenants")


    __table_args__ = (
        PrimaryKeyConstraint('user_id', 'tenant_id'),
    )

class Tenant(Base):
    __tablename__ = 'tenants'

    id: Mapped[str] = mapped_column(String(50), primary_key=True, default=lambda: str(uuid_pkg.uuid4()))
    name: Mapped[str] = mapped_column(String)
    api_key: Mapped[str] = mapped_column(String(50))
    parent_id: Mapped[str] = mapped_column(String(50))

    user_tenants: Mapped[List["UserTenant"]] = relationship(back_populates="tenant")

class Role(Base):
    __tablename__ = 'roles'

    id: Mapped[str] = mapped_column(String(50), primary_key=True)
    name: Mapped[str] = mapped_column(String)
    description: Mapped[str] = mapped_column(Text)

    user_tenants: Mapped[List["UserTenant"]] = relationship(back_populates="role")
    permissions: Mapped[List["Permission"]] = relationship(back_populates="role")

class Permission(Base):
    __tablename__ = 'permissions'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    feature: Mapped[str] = mapped_column(String, nullable=False)
    action: Mapped[str] = mapped_column(String, nullable=False)
    role_id: Mapped[str] = mapped_column(String(50), ForeignKey('roles.id'), nullable=False)
    description: Mapped[str] = mapped_column(Text)

    role: Mapped["Role"] = relationship(back_populates="permissions")
    user_tenant_permissions: Mapped[List["UserTenantPermission"]] = relationship(back_populates="permission")

    __table_args__ = (
        UniqueConstraint('feature', 'action', 'role_id'),
    )


class UserTenantPermission(Base):
    __tablename__ = "user_tenant_permissions"

    user_id: Mapped[str] = mapped_column(String(50), nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(50), nullable=False)
    permission_id: Mapped[int] = mapped_column(Integer, ForeignKey("permissions.id"), nullable=False)

    permission: Mapped["Permission"] = relationship(back_populates="user_tenant_permissions")

    __table_args__ = (
        PrimaryKeyConstraint("user_id", "tenant_id", "permission_id"),
    )


