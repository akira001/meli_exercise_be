import jwt
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.api.auth.schemas.auth_schemas import CurrentRole, CurrentUser
from src.core.commons.error_code import ErrorCode
from src.core.commons.error_message_commons import INVALID_SESSION
from src.core.commons.message_commons import PERMISSION_DENIED
from src.core.configs import settings
from src.core.database import get_db
from src.core.exception.application_exceptions import (
    AuthenticationException,
    InvalidSessionException,
    PermissionDeniedException,
)
from src.core.models.models import (
    PermissionModel,
    UserModel,
    UserTenantModel,
    UserTenantPermissionModel,
)
from src.core.utils.function_utils import validate_user_session

security_scheme = HTTPBearer()


def get_current_user(
    db: Session = Depends(get_db),
    credentials: HTTPAuthorizationCredentials = Depends(security_scheme),
):
    try:
        decoded_token = jwt.decode(
            credentials.credentials,
            settings.SECRET_KEY,
            algorithms=[settings.ALGORITHM],
        )
        user = CurrentUser(**decoded_token)

        current_user_tenant: UserTenantModel = db.execute(
            select(UserTenantModel).where(UserTenantModel.user_id == user.user_id, UserTenantModel.tenant_id == user.tenant.id)
        ).scalar_one_or_none()

        if not current_user_tenant:
            raise AuthenticationException()

        current_user = db.execute(select(UserModel).where(UserModel.id == current_user_tenant.user_id)).scalar_one_or_none()
        if not current_user or current_user.is_active is False or current_user.deleted_at:
            raise AuthenticationException()

        session_id = decoded_token.get("sessionId")
        if not session_id:
            raise AuthenticationException()

        if not validate_user_session(user.user_id, session_id):
            raise InvalidSessionException(INVALID_SESSION, ErrorCode.INVALID_SESSION)

        user.role = CurrentRole(id=current_user_tenant.role.id, name=current_user_tenant.role.name)
        user.gender = current_user_tenant.gender
        user.user_uuid = current_user_tenant.user.user_id_recommendation
        user.session_id = session_id
        return user

    except InvalidSessionException:
        raise InvalidSessionException(INVALID_SESSION, ErrorCode.INVALID_SESSION)
    except Exception:
        raise AuthenticationException()


def require_permission(feature: str, action: str):
    def dependency(
        db: Session = Depends(get_db),
        current_user: CurrentUser = Depends(get_current_user),
    ):
        if not user_has_permission(feature, action, db, current_user):
            raise PermissionDeniedException(PERMISSION_DENIED.format(feature=feature, action=action))
        return current_user

    return dependency


def user_has_permission(
    feature: str,
    action: str,
    db: Session = Depends(get_db),
    current_user: CurrentUser = Depends(get_current_user),
):
    permission = (
        db.query(PermissionModel.id)
        .filter(
            PermissionModel.feature == feature,
            PermissionModel.action == action,
            PermissionModel.role_id == current_user.role.id,
        )
        .scalar()
    )

    if not permission:
        return False

    return (
        db.query(UserTenantPermissionModel)
        .filter(
            UserTenantPermissionModel.user_id == current_user.user_id,
            UserTenantPermissionModel.tenant_id == current_user.tenant.id,
            UserTenantPermissionModel.permission_id == permission,
        )
        .first()
        is not None
    )
