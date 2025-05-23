import datetime
from typing import List
import uuid as uuid_pkg

from sqlalchemy import (
    Integer, String, Boolean, DateTime, Text,
    ForeignKey, UniqueConstraint, Table, Column
)
from sqlalchemy.orm import (
    DeclarativeBase, Mapped, mapped_column, relationship
)

class Base(DeclarativeBase):
    pass


user_permissions_association_table = Table(
    'user_permissions',
    Base.metadata,
    Column('user_id', String(50), ForeignKey('users.id', ondelete='CASCADE'), primary_key=True),
    Column('permission_id', Integer, ForeignKey('permissions.id', ondelete='CASCADE'), primary_key=True)
)

class User(Base):
    __tablename__ = 'users'

    id: Mapped[str] = mapped_column(String(50), primary_key=True, default=lambda: str(uuid_pkg.uuid4()))
    phone: Mapped[str] = mapped_column(String(32), unique=True, nullable=False)
    role_id: Mapped[str] = mapped_column(String(50), ForeignKey('roles.id'), nullable=False)
    tenant_id: Mapped[str] = mapped_column(String(50), ForeignKey('tenants.id'), nullable=False)
    user_name: Mapped[str] = mapped_column(String)
    birth_year: Mapped[int] = mapped_column(Integer)
    gender: Mapped[str] = mapped_column(String)
    height: Mapped[int] = mapped_column(Integer)
    weight: Mapped[int] = mapped_column(Integer)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True)
    otp: Mapped[str] = mapped_column(String(4))
    user_id_recommendation: Mapped[str] = mapped_column(String(50))
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, default=datetime.datetime.now)
    updated_at: Mapped[datetime.datetime] = mapped_column(DateTime, default=datetime.datetime.now, onupdate=datetime.datetime.now)
    invited_by_user_id: Mapped[str] = mapped_column(String(50), ForeignKey('users.id'), nullable=True)
    invitation_link: Mapped[str] = mapped_column(Text)

    role: Mapped["Role"] = relationship("Role", back_populates="users")
    tenant: Mapped["Tenant"] = relationship("Tenant", back_populates="users")
    permissions: Mapped[List["Permission"]] = relationship("Permission", secondary=user_permissions_association_table,
                                                           back_populates="users")


class Role(Base):
    __tablename__ = 'roles'

    id: Mapped[str] = mapped_column(String(50), primary_key=True, default=lambda: str(uuid_pkg.uuid4()))
    name: Mapped[str] = mapped_column(String)
    code: Mapped[str] = mapped_column(String)
    description: Mapped[str] = mapped_column(Text)

    users: Mapped[List["User"]] = relationship(back_populates="role")
    permissions: Mapped[List["Permission"]] = relationship(back_populates="role")

class Permission(Base):
    __tablename__ = 'permissions'

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    feature: Mapped[str] = mapped_column(String, nullable=False)
    action: Mapped[str] = mapped_column(String, nullable=False)
    role_id: Mapped[str] = mapped_column(String(50), ForeignKey('roles.id'), nullable=False)
    description: Mapped[str] = mapped_column(Text)

    __table_args__ = (
        UniqueConstraint('feature', 'action', 'role_id'),
    )

    role: Mapped["Role"] = relationship("Role", back_populates="permissions")
    users: Mapped[List["User"]] = relationship("User", secondary=user_permissions_association_table,
                                                         back_populates="permissions")


class Tenant(Base):
    __tablename__ = 'tenants'

    id: Mapped[str] = mapped_column(String(50), primary_key=True, default=lambda: str(uuid_pkg.uuid4()))
    name: Mapped[str] = mapped_column(String)
    created_at: Mapped[datetime.datetime] = mapped_column(DateTime, default=datetime.datetime.now)

    users: Mapped[List["User"]] = relationship(back_populates="tenant")

