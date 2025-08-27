import random
from datetime import datetime, timedelta, timezone
from typing import List, Tuple

from jwt import ExpiredSignatureError, decode, encode
from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from src.api.auth.schemas.auth_schemas import (
    CurrentRole,
    CurrentTenant,
    CurrentUser,
    OtpVerify,
    TokenResponse,
)
from src.core.commons.error_message_commons import (
    ACCOUNT_DEACTIVATED,
    INVALID_PHONE_FORMAT,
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
from src.core.constants.data_constants import (
    COUNTRY_CODE_TO_TIMEZONE,
    PHONE_DEFAULT,
    PHONE_PATTERN,
    ROOT_PHONE,
)
from src.core.enums import enums
from src.core.enums.enums import JoinMethod, MemberStatus, Role
from src.core.exception.application_exceptions import (
    AccountDeactivatedException,
    AuthenticationException,
    InvalidRefreshTokenException,
    NoDataException,
    NotFoundException,
    RefreshTokenExpiredException,
    ValidationException,
    WrongOtpException,
)
from src.core.models.models import (
    AccessLogModel,
    PermissionModel,
    RoleModel,
    TenantModel,
    UserModel,
    UserTenantModel,
    UserTenantPermissionModel,
)
from src.wrs.api import wrs_auth

MAX_ATTEMPTS = 3
OTP_EXPIRY_SECONDS = 180
otp_attempts = {}
otp_store = {}
banned_numbers = set()


def create_otp(phone: str, country_code: str, is_mobile: bool, extra_check: bool, api_key: str, db: Session, roles: List[Role]):
    if not PHONE_PATTERN.match(phone):
        raise ValidationException(INVALID_PHONE_FORMAT)

    tenant: TenantModel | None = db.query(TenantModel).filter(TenantModel.id == api_key).first()
    if not tenant:
        raise NotFoundException(TENANT_NOT_FOUND)

    user = db.query(UserModel).filter(UserModel.phone == phone).first()

    current_time = datetime.now(timezone.utc)
    if user and user.deleted_at:
        days_since_deletion = (current_time.date() - user.deleted_at.date()).days
        if days_since_deletion < 30:
            raise AccountDeactivatedException(ACCOUNT_DEACTIVATED)
        else:
            user.phone = PHONE_DEFAULT
            db.flush()
            user = None

    if user and not user.is_active:
        raise AccountDeactivatedException(ACCOUNT_DEACTIVATED)

    otp = "1234"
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
        raise AccountDeactivatedException(ACCOUNT_DEACTIVATED)

    record = otp_store.get(phone)
    if not record:
        raise NoDataException(OTP_EXPIRED_NOT_FOUND)

    current_time = datetime.now(timezone.utc)
    stored_otp, expires_at = record
    if current_time > expires_at:
        otp_store.pop(phone, None)
        raise NoDataException(OTP_EXPIRED)

    user: UserModel | None = db.query(UserModel).filter(UserModel.phone == phone).first()
    if not user:
        raise NotFoundException(USER_NOT_FOUND)

    if not user.is_active:
        raise AccountDeactivatedException(ACCOUNT_DEACTIVATED)

    count = otp_attempts.get(phone, 0)
    if user.otp != otp:
        count += 1
        otp_attempts[phone] = count

        if count < MAX_ATTEMPTS:
            raise WrongOtpException(WRONG_OTP_ATTEMPT.format(ATTEMPT=count, ATTEMPT_REMAINING=MAX_ATTEMPTS - count))

        # banned_numbers.add(phone)
        raise AccountDeactivatedException(ACCOUNT_DEACTIVATED)

    user.last_login = current_time

    current_tenant_id = get_current_tenant_id(user)

    access_log = create_access_log(
        user.id, current_tenant_id, request.app_os, request.app_version, request.app_model, request.country_code, current_time
    )
    db.add(access_log)

    db.commit()

    otp_attempts.pop(phone, None)
    banned_numbers.discard(phone)
    otp_store.pop(phone, None)

    user_tenant = get_user_tenant(user.id, current_tenant_id, extra_check, db)

    access_token, refresh_token_data = create_token(user, user_tenant.role, user_tenant)

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token_data,
        is_has_basic_info=user.user_id_recommendation is not None,
    )


def create_token(user: UserModel, role: RoleModel, user_tenant: UserTenantModel) -> Tuple[str, str]:
    access_exp = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    refresh_exp = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAY)

    tenant = user_tenant.tenant

    user_payload = get_user_payload(user, tenant, role, user_tenant)

    access_payload = {
        "userId": user_payload.user_id,
        "phone": user_payload.phone,
        "userUuid": user_payload.user_uuid,
        "gender": user_payload.gender,
        "role": user_payload.role.model_dump(),
        "tenant": user_payload.tenant.model_dump(),
        "exp": int(access_exp.timestamp()),
    }

    refresh_payload = {
        "userId": str(user.id),
        "type": "refresh",
        "exp": int(refresh_exp.timestamp()),
    }

    access_token = encode(access_payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    refresh_token_data = encode(refresh_payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)
    return access_token, refresh_token_data


def refresh_token(refresh_token_data: str, api_key: str, extra_check: bool, db: Session):
    try:
        decoded = decode(refresh_token_data, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])

        if decoded.get("type") != "refresh":
            raise InvalidRefreshTokenException(INVALID_TOKEN_TYPE)

        access_exp = datetime.now(timezone.utc) + timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)

        new_refresh_exp = datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAY)

        user_id = decoded.get("userId")
        user = db.execute(select(UserModel).where(UserModel.id == user_id)).scalar_one_or_none()
        current_tenant_id = get_current_tenant_id(user)
        user_tenant = get_user_tenant(user_id, current_tenant_id, extra_check, db)

        if not user_tenant:
            raise NotFoundException(USER_NOT_FOUND)

        user_payload = get_user_payload(user_tenant.user, user_tenant.tenant, user_tenant.role, user_tenant)

        access_payload = {
            "userId": user_payload.user_id,
            "phone": user_payload.phone,
            "userUuid": user_payload.user_uuid,
            "gender": user_payload.gender,
            "role": user_payload.role.model_dump(),
            "tenant": user_payload.tenant.model_dump(),
            "exp": int(access_exp.timestamp()),
        }

        new_refresh_payload = {
            "userId": user_payload.user_id,
            "type": "refresh",
            "exp": int(new_refresh_exp.timestamp()),
        }

        access_token = encode(access_payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)

        new_refresh_token = encode(new_refresh_payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)

        return TokenResponse(
            access_token=access_token,
            refresh_token=new_refresh_token,
            is_has_basic_info=user_tenant.user.user_id_recommendation is not None,
        )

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
            ]
        ),
        PermissionModel.action.in_([enums.Action.CREATE.name, enums.Action.READ.name, enums.Action.UPDATE.name]),
        PermissionModel.role_id == role.id,
    )
    return db.execute(permissions_stmt).scalars().all()


def create_access_log(
    user_id: str,
    tenant_id: str,
    app_os: str | None,
    app_version: str | None,
    app_model: str | None,
    country_code: str | None,
    current_time: datetime,
) -> AccessLogModel:
    time_zone = COUNTRY_CODE_TO_TIMEZONE.get(int(country_code) if country_code else None)
    access_log = AccessLogModel(
        user_id=user_id,
        tenant_id=tenant_id,
        app_os=app_os,
        app_version=app_version,
        app_model=app_model,
        country_code=country_code,
        time_zone=time_zone,
        start_at=current_time,
        created_at=current_time,
        updated_at=current_time,
    )
    return access_log


def get_current_tenant_id(user: UserModel) -> str:
    user_tenant = user.user_tenants[0] if user.user_tenants else None
    if not user_tenant:
        raise NotFoundException(TENANT_NOT_FOUND)
    tenant_id = user_tenant.tenant_id
    return tenant_id
