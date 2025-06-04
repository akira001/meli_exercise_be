import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from src.api.auth.schemas.auth_schemas import CurrentUser
from src.core.commons.message_commons import PERMISSION_DENIED
from src.core.configs import settings
from src.core.database import get_db
from src.core.exception.application_exceptions import (
    AuthenticationException,
    PermissionDeniedException,
)
from src.core.models.models import Permission, UserTenantPermission

security_scheme = HTTPBearer()


def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security_scheme),
):
    try:
        decoded_token = jwt.decode(
            credentials.credentials,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
        )
        return CurrentUser(**decoded_token)
    except Exception:
        raise AuthenticationException()


def require_permission(feature: str, action: str):
    def dependency(
        db: Session = Depends(get_db),
        current_user: CurrentUser = Depends(get_current_user),
    ):
        if not user_has_permission(feature, action, db, current_user):
            raise PermissionDeniedException(
                PERMISSION_DENIED.format(feature=feature, action=action)
            )
        return current_user

    return dependency


def user_has_permission(
    feature: str,
    action: str,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    permission = (
        db.query(Permission.id)
        .filter(
            Permission.feature == feature,
            Permission.action == action,
            Permission.role_id == current_user.role.id,
        )
        .scalar()
    )

    if not permission:
        return False

    return (
        db.query(UserTenantPermission)
        .filter(
            UserTenantPermission.user_id == current_user.user_id,
            UserTenantPermission.tenant_id == current_user.tenant.id,
            UserTenantPermission.permission_id == permission,
        )
        .first()
        is not None
    )
