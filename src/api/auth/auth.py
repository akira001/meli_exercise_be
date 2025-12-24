import random
import uuid
from datetime import datetime, timedelta, timezone
from typing import List, Tuple

from jwt import ExpiredSignatureError, decode, encode
from sqlalchemy import delete, select
from sqlalchemy.orm import Session, joinedload

from src.api.auth import create_access_payload, create_refresh_payload
from src.api.auth.schemas.auth_schemas import (
    CurrentRole,
    CurrentTenant,
    CurrentUser,
    LogoutRequest,
    OtpVerify,
    TokenResponse,
)
from src.core.commons.error_code import ErrorCode
from src.core.commons.error_message_commons import (
    ACCOUNT_DEACTIVATED,
    INVALID_PHONE_FORMAT,
    INVALID_SESSION,
    INVALID_TOKEN_TYPE,
    OTP_EXPIRED,
    OTP_EXPIRED_NOT_FOUND,
    PHONE_NOT_FOUND,
    TENANT_NOT_FOUND,
    USER_NOT_FOUND,
    WRONG_OTP_ATTEMPT,
)
from src.core.commons.message_commons import (
    INVALID_REFRESH_TOKEN,
    REFRESHED_TOKEN_EXPIRED,
)
from src.core.configs import settings
from src.core.configuration.redis_configuration import redis_service
from src.core.constants.data_constants import (
    MAX_ATTEMPTS,
    OTP_DEFAULT,
    OTP_EXPIRY_SECONDS,
    PHONE_PATTERN,
    ROOT_PHONE,
)
from src.core.enums import enums
from src.core.enums.enums import JoinMethod, MemberStatus, Role
from src.core.exception.application_exceptions import (
    AccountDeactivatedException,
    AuthenticationException,
    InvalidRefreshTokenException,
    InvalidSessionException,
    NoDataException,
    NotFoundException,
    RefreshTokenExpiredException,
    ValidationException,
    WrongOtpException,
)
from src.core.models.models import (
    PermissionModel,
    RoleModel,
    TenantModel,
    UserDeviceModel,
    UserModel,
    UserTenantModel,
    UserTenantPermissionModel,
)
from src.core.utils.function_utils import USER_SESSION_PREFIX, validate_user_session
from src.wrs.api import wrs_auth

otp_attempts = {}
otp_store = {}
banned_numbers = set()


def create_otp(phone: str, country_code: str, is_mobile: bool, extra_check: bool, api_key: str, db: Session, roles: List[Role]):
    if not PHONE_PATTERN.match(phone):
        raise ValidationException(INVALID_PHONE_FORMAT)

    tenant: TenantModel | None = db.query(TenantModel).filter(TenantModel.id == api_key).first()
    if not tenant:
        raise NotFoundException(TENANT_NOT_FOUND)

    user = db.query(UserModel).filter(UserModel.phone == phone, UserModel.deleted_at.is_(None)).first()

    current_time = datetime.now(timezone.utc)

    if user and not user.is_active:
        raise AccountDeactivatedException(ACCOUNT_DEACTIVATED, ErrorCode.USER_DEACTIVATED)

    otp = OTP_DEFAULT
    if not settings.IS_SANDBOX and phone not in ROOT_PHONE.values():
        otp = str(random.randint(1000, 9999))

    if not user:
        if not is_mobile:
            raise NotFoundException(PHONE_NOT_FOUND)

        role = db.query(RoleModel).filter(RoleModel.id == enums.Role.USER_PLAYER.value[0]).first()
        user = UserModel(
            phone=phone,
            otp=otp,
            member_status=MemberStatus.GENERAL.name,
            join_method=JoinMethod.JOIN.name,
            created_at=current_time,
            updated_at=current_time,
        )
        db.add(user)
        db.flush()

        user_tenant = UserTenantModel(user_id=user.id, tenant_id=str(tenant.id), role_id=str(role.id))
        db.add(user_tenant)

        user_tenant_permissions = []
        permissions = get_permissions_basic_info_user(role, db)
        for permission in permissions:
            utp = UserTenantPermissionModel(user_id=user.id, tenant_id=tenant.id, permission_id=permission.id)
            user_tenant_permissions.append(utp)

        db.add_all(user_tenant_permissions)
        db.commit()
        db.refresh(user)
    else:

        current_tenant_id = get_current_tenant_id(user)
        user_tenant_role = (
            db.query(UserTenantModel)
            .filter(UserTenantModel.user_id == user.id, UserTenantModel.tenant_id == current_tenant_id)
            .first()
        )

        if not user_tenant_role and extra_check:
            tenant_id = db.scalars(select(TenantModel.id).where(TenantModel.parent_id == api_key)).first()

            user_tenant_role = (
                db.query(UserTenantModel)
                .filter(UserTenantModel.user_id == user.id, UserTenantModel.tenant_id == tenant_id)
                .first()
            )

        if not user_tenant_role or user_tenant_role.role_id not in [e.value[0] for e in roles]:
            raise AuthenticationException()

        user.otp = otp
        db.commit()

    expires_at = datetime.now(timezone.utc) + timedelta(seconds=OTP_EXPIRY_SECONDS)

    otp_store[phone] = (otp, expires_at)

    if not settings.IS_SANDBOX and phone not in ROOT_PHONE.values():
        wrs_auth.sent_otp(phone, country_code, otp)


def verify_otp_and_login(request: OtpVerify, api_key: str, extra_check: bool, db: Session):
    phone = request.phone_number
    otp = request.otp

    if phone in banned_numbers:
        raise AccountDeactivatedException(ACCOUNT_DEACTIVATED, ErrorCode.USER_DEACTIVATED)

    record = otp_store.get(phone)
    if not record:
        raise NoDataException(OTP_EXPIRED_NOT_FOUND)

    current_time = datetime.now(timezone.utc)
    stored_otp, expires_at = record
    if current_time > expires_at:
        otp_store.pop(phone, None)
        raise NoDataException(OTP_EXPIRED)

    user: UserModel | None = db.query(UserModel).filter(UserModel.phone == phone, UserModel.deleted_at.is_(None)).first()
    if not user:
        raise NotFoundException(USER_NOT_FOUND)

    if not user.is_active:
        raise AccountDeactivatedException(ACCOUNT_DEACTIVATED, ErrorCode.USER_DEACTIVATED)

    count = otp_attempts.get(phone, 0)
    if user.otp != otp:
        count += 1
        otp_attempts[phone] = count

        if count < MAX_ATTEMPTS:
            raise WrongOtpException(
                WRONG_OTP_ATTEMPT.format(ATTEMPT=count, ATTEMPT_REMAINING=MAX_ATTEMPTS - count), ErrorCode.WRONG_OTP_INPUT
            )
        else:
            raise WrongOtpException(
                WRONG_OTP_ATTEMPT.format(ATTEMPT=MAX_ATTEMPTS, ATTEMPT_REMAINING=0), ErrorCode.WRONG_OTP_INPUT
            )

        # banned_numbers.add(phone)
        # raise AccountDeactivatedException(ACCOUNT_DEACTIVATED, ErrorCode.USER_DEACTIVATED)

    user.last_login = current_time

    current_tenant_id = get_current_tenant_id(user)

    db.commit()

    otp_attempts.pop(phone, None)
    banned_numbers.discard(phone)
    otp_store.pop(phone, None)

    user_tenant = get_user_tenant(user.id, current_tenant_id, extra_check, db)

    session_id = create_user_session_mobile(user.id, current_tenant_id)

    access_token, refresh_token_data = create_token(user, user_tenant.role, user_tenant, session_id)

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token_data,
        is_has_basic_info=user.user_id_recommendation is not None,
    )


def create_token(user: UserModel, role: RoleModel, user_tenant: UserTenantModel, session_id) -> Tuple[str, str]:
    access_exp = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    refresh_exp = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAY)

    tenant = user_tenant.tenant

    user_payload = get_user_payload(user, tenant, role, user_tenant)

    access_payload = create_access_payload(user_payload, access_exp, session_id)
    refresh_payload = create_refresh_payload(user_payload.user_id, user_payload.tenant.id, refresh_exp, session_id)

    access_token = encode(access_payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    refresh_token_data = encode(refresh_payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return access_token, refresh_token_data


def refresh_token(refresh_token_data: str, api_key: str, extra_check: bool, db: Session):
    try:
        decoded = decode(refresh_token_data, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])

        if decoded.get("type") != "refresh":
            raise InvalidRefreshTokenException(INVALID_TOKEN_TYPE)

        access_exp = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)

        user_id = decoded.get("userId")
        tenant_id = decoded.get("tenantId")
        session_id = decoded.get("sessionId")

        if not session_id or not validate_user_session(user_id, session_id):
            raise InvalidSessionException(INVALID_SESSION, ErrorCode.INVALID_SESSION)

        user_tenant = db.execute(
            select(UserTenantModel)
            .join(UserModel)
            .where(
                UserTenantModel.tenant_id == tenant_id,
                UserTenantModel.role_id == enums.Role.USER_PLAYER.value[0],
                UserModel.id == user_id,
            )
        ).scalar_one_or_none()

        if not user_tenant:
            raise NotFoundException(USER_NOT_FOUND)
        user = user_tenant.user

        if not user.is_active or user.deleted_at is not None:
            raise AccountDeactivatedException(ACCOUNT_DEACTIVATED, ErrorCode.USER_DEACTIVATED)
        user_payload = get_user_payload(user, user_tenant.tenant, user_tenant.role, user_tenant)

        access_payload = create_access_payload(user_payload, access_exp, session_id)
        access_token = encode(access_payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)

        return TokenResponse(
            access_token=access_token,
            refresh_token=refresh_token_data,
            is_has_basic_info=user_tenant.user.user_id_recommendation is not None,
        )

    except InvalidSessionException:
        raise InvalidSessionException(INVALID_SESSION, ErrorCode.INVALID_SESSION)
    except ExpiredSignatureError:
        raise RefreshTokenExpiredException(REFRESHED_TOKEN_EXPIRED)
    except Exception:
        raise InvalidRefreshTokenException(INVALID_REFRESH_TOKEN)


def get_user_payload(user: UserModel, tenant: TenantModel, role: RoleModel, user_tenant: UserTenantModel) -> CurrentUser:
    return CurrentUser(
        user_id=user.id,
        phone=user.phone,
        user_uuid=user.user_id_recommendation,
        gender=user_tenant.gender,
        role=CurrentRole(id=role.id, name=role.name),
        tenant=CurrentTenant(id=tenant.id, name=tenant.name),
    )


def get_user_tenant(user_id: str, tenant_id: str, extra_check: bool, db: Session) -> UserTenantModel:
    user_tenant: UserTenantModel | None = (
        db.query(UserTenantModel)
        .options(joinedload(UserTenantModel.user), joinedload(UserTenantModel.tenant))
        .filter(UserTenantModel.tenant_id == tenant_id, UserTenantModel.user_id == user_id)
        .first()
    )

    if not user_tenant and extra_check:
        tenant_id = db.scalars(select(TenantModel.id).where(TenantModel.parent_id == tenant_id)).first()

        user_tenant = (
            db.query(UserTenantModel).filter(UserTenantModel.user_id == user_id, UserTenantModel.tenant_id == tenant_id).first()
        )

    if not user_tenant:
        raise NotFoundException(USER_NOT_FOUND)

    return user_tenant


def get_permissions_basic_info_user(role, db):
    permissions_stmt = select(PermissionModel).where(
        PermissionModel.feature.in_(
            [
                enums.Feature.WORKOUT.name,
                enums.Feature.BASIC_INFORMATION.name,
                enums.Feature.STEP.name,
                enums.Feature.SUMMARY.name,
                enums.Feature.ONGOING_PROGRAM.name,
                enums.Feature.INQUIRY.name,
                enums.Feature.NOTIFICATION.name,
                enums.Feature.FAQ.name,
            ]
        ),
        PermissionModel.action.in_([enums.Action.CREATE.name, enums.Action.READ.name, enums.Action.UPDATE.name]),
        PermissionModel.role_id == role.id,
    )
    return db.execute(permissions_stmt).scalars().all()


def get_current_tenant_id(user: UserModel) -> str:
    user_tenant = user.user_tenants[0] if user.user_tenants else None
    if not user_tenant:
        raise NotFoundException(TENANT_NOT_FOUND)
    tenant_id = user_tenant.tenant_id
    return tenant_id


def create_user_session_mobile(user_id: str, tenant_id: str) -> str:
    session_id = str(uuid.uuid4())
    session_key = f"{USER_SESSION_PREFIX}:{user_id}:{session_id}"

    session_data = {
        "user_id": str(user_id),
        "tenant_id": str(tenant_id),
    }

    redis_service.hsetex(
        name=session_key,
        mapping=session_data,
        ex=settings.REFRESH_TOKEN_EXPIRE_DAY * 24 * 60 * 60,
    )
    return session_id


def logout(request: LogoutRequest, current_user: CurrentUser, db: Session):
    user_id = current_user.user_id
    session_id = current_user.session_id

    pattern = f"{USER_SESSION_PREFIX}:{user_id}:{session_id}"
    existing_sessions = redis_service.keys(pattern)

    for session_key in existing_sessions:
        redis_service.delete(session_key)

    db.execute(delete(UserDeviceModel).where(UserDeviceModel.device_token == request.device_token))
    db.commit()
