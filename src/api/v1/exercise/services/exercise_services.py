import random
from datetime import datetime, timedelta, timezone
from typing import Callable, List

from sqlalchemy import exists, select
from sqlalchemy.orm import Session, joinedload

from src.api.auth.schemas.auth_schemas import CurrentUser
from src.api.v1.exercise.schemas import convert_date_to_utc_z
from src.api.v1.exercise.schemas.exercise_schemas import (
    ApplyProtocol,
    BasicInformation,
    BasicInformationUpdate,
    CreateAccessLog,
    CreateDeviceToken,
    OtpVerifyWithdraw,
    TreatmentBasicInfo,
    UserInfo,
)
from src.core.commons.error_code import ErrorCode
from src.core.commons.error_message_commons import (
    MISSING_SENT_BASIC_INFO,
    OTP_EXPIRED,
    OTP_EXPIRED_NOT_FOUND,
    USER_NOT_FOUND,
    WRONG_OTP_INPUT_WITHDRAW,
)
from src.core.configs import settings
from src.core.constants.data_constants import (
    COUNTRY_CODE_TO_TIMEZONE,
    MAX_ATTEMPTS,
    OTP_DEFAULT,
    OTP_EXPIRY_SECONDS,
    PHONE_DEFAULT,
    ROOT_PHONE,
)
from src.core.constants.protocol_constants import PROTOCOL_TYPE
from src.core.enums.enums import Gender, HealthHistoryType, MemberStatus, ProtocolStatus
from src.core.exception.application_exceptions import (
    NoDataException,
    NotFoundException,
    WrongOtpException,
)
from src.core.models.models import (
    AccessLogModel,
    HealthHistoryModel,
    UserDeviceModel,
    UserModel,
    UserTenantModel,
    UserTreatmentModel,
)
from src.wrs.api import user_client, wrs_auth
from src.wrs.schemas.user_schemas import UserBasicInfoWRS

otp_attempts = {}
otp_store = {}


def save_basic_information(
    basic_info_request: BasicInformation,
    current_user: CurrentUser,
    db: Session,
):
    user: UserModel | None = db.query(UserModel).filter(UserModel.id == current_user.user_id).first()
    if not user:
        raise NotFoundException(USER_NOT_FOUND)

    current_time = datetime.now(timezone.utc)
    user.user_name = basic_info_request.name
    tenant_id = current_user.tenant.id

    user_tenant: UserTenantModel | None = (
        db.query(UserTenantModel)
        .filter(
            UserTenantModel.user_id == current_user.user_id,
            UserTenantModel.tenant_id == tenant_id,
        )
        .options(joinedload(UserTenantModel.role))
        .first()
    )
    if not user_tenant:
        raise NotFoundException(USER_NOT_FOUND)

    user_tenant.date_of_birth = basic_info_request.date_of_birth
    user_tenant.gender = basic_info_request.gender.value
    user_tenant.height = basic_info_request.height
    user_tenant.weight = basic_info_request.weight
    user_tenant.is_changed = basic_info_request.is_changed

    db.add(user_tenant)

    gender = Gender.MALE if basic_info_request.gender == Gender.MALE else Gender.FEMALE

    wrs_basic_info = UserBasicInfoWRS(
        userUuid=current_user.user_id,
        gender=str(gender.value),
        birthyear=basic_info_request.date_of_birth.year,
        height=basic_info_request.height,
        weight=basic_info_request.weight,
    )

    client_user = user_client.create_user_client(wrs_basic_info.model_dump())
    if client_user:
        user.user_id_recommendation = client_user.userUuid
        user.registered_at = current_time
        db.add(user)

    create_bmi_history(current_user, basic_info_request.height, basic_info_request.weight, db)
    db.commit()


def update_basic_information(
    basic_info_request: BasicInformationUpdate,
    current_user: CurrentUser,
    db: Session,
):
    user = db.execute(select(UserModel).where(UserModel.id == current_user.user_id)).scalar_one_or_none()

    if not user:
        raise NotFoundException(USER_NOT_FOUND)

    if not user.user_id_recommendation:
        raise NotFoundException(MISSING_SENT_BASIC_INFO)

    if "name" in basic_info_request.model_fields_set:
        user.user_name = basic_info_request.name

    tenant_id = current_user.tenant.id
    user_tenant = db.execute(
        select(UserTenantModel)
        .where(UserTenantModel.user_id == current_user.user_id, UserTenantModel.tenant_id == tenant_id)
        .options(joinedload(UserTenantModel.role))
    ).scalar_one_or_none()

    if not user_tenant:
        raise NotFoundException(USER_NOT_FOUND)

    user_id = user.id

    user_tenant_upsert_data: dict[str, Callable[[UserTenantModel, BasicInformationUpdate], None]] = {
        "date_of_birth": lambda model, req: setattr(model, "date_of_birth", req.date_of_birth),
        "gender": lambda model, req: setattr(model, "gender", req.gender.value),
        "height": lambda model, req: setattr(model, "height", req.height),
        "weight": lambda model, req: setattr(model, "weight", req.weight),
        "is_changed": lambda model, req: setattr(model, "is_changed", req.is_changed),
    }

    for key in basic_info_request.model_fields_set & user_tenant_upsert_data.keys():
        user_tenant_upsert_data[key](user_tenant, basic_info_request)

    if "height" in basic_info_request.model_fields_set or "weight" in basic_info_request.model_fields_set:
        create_bmi_history(current_user, user_tenant.height, user_tenant.weight, db)

    new_models = []
    if "treatments" in basic_info_request.model_fields_set:
        if not basic_info_request.treatments:
            db.query(UserTreatmentModel).filter(
                UserTreatmentModel.user_id == user_id, UserTreatmentModel.tenant_id == tenant_id
            ).delete(synchronize_session="fetch")
        else:
            treatment_models = (
                db.execute(
                    select(UserTreatmentModel).where(
                        UserTreatmentModel.user_id == user_id, UserTreatmentModel.tenant_id == tenant_id
                    )
                )
                .scalars()
                .all()
            )

            existing_treatments = {}
            treatment_other = None

            for item in treatment_models:
                if item.treatment_uuid is None:
                    treatment_other = item
                else:
                    existing_treatments[item.treatment_uuid] = item

            request_treatment_ids = set()
            has_other_treatment = False

            for item in basic_info_request.treatments:
                treatment_uuid = item.id

                if treatment_uuid is None:
                    has_other_treatment = True
                else:
                    request_treatment_ids.add(treatment_uuid)

                existing_treatment = existing_treatments.get(treatment_uuid)

                if existing_treatment:
                    existing_treatment.treatment_name = item.name
                    existing_treatment.occurrence_date = item.occurrence_date
                else:
                    if treatment_uuid is None and treatment_other:
                        treatment_other.treatment_name = item.name
                        treatment_other.occurrence_date = item.occurrence_date
                    else:
                        new_models.append(
                            UserTreatmentModel(
                                user_id=user_id,
                                tenant_id=tenant_id,
                                treatment_uuid=treatment_uuid,
                                treatment_name=item.name,
                                occurrence_date=item.occurrence_date,
                            )
                        )

            uuids_to_delete = [uuid for uuid in existing_treatments.keys() if uuid not in request_treatment_ids]
            if uuids_to_delete:
                db.query(UserTreatmentModel).filter(
                    UserTreatmentModel.user_id == user_id,
                    UserTreatmentModel.tenant_id == tenant_id,
                    UserTreatmentModel.treatment_uuid.in_(uuids_to_delete),
                ).delete(synchronize_session="fetch")

            if treatment_other and not has_other_treatment:
                db.query(UserTreatmentModel).filter(
                    UserTreatmentModel.user_id == user_id,
                    UserTreatmentModel.tenant_id == tenant_id,
                    UserTreatmentModel.treatment_uuid.is_(None),
                ).delete(synchronize_session="fetch")

    if new_models:
        db.add_all(new_models)
    db.flush()
    update_member_status_by_treatment(user_id, tenant_id, user, db)

    treatment_requests = basic_info_request.treatments if basic_info_request.treatments else []
    if "treatments" not in basic_info_request.model_fields_set:
        treatment_models = (
            db.execute(
                select(UserTreatmentModel).where(UserTreatmentModel.user_id == user_id, UserTreatmentModel.tenant_id == tenant_id)
            )
            .scalars()
            .all()
        )

        for item in treatment_models:
            treatment_requests.append(
                TreatmentBasicInfo(
                    id=item.treatment_uuid,
                    name=item.treatment_name,
                    occurrence_date=item.occurrence_date,
                )
            )

    treatments_wrs = [
        {
            **({"treatmentId": item.id} if item.id else {}),
            "treatmentName": item.name,
            "treatmentOn": convert_date_to_utc_z(item.occurrence_date),
        }
        for item in treatment_requests
    ]

    basic_info = {
        "userUuid": user.user_id_recommendation,
        "gender": user_tenant.gender,
        "birthyear": getattr(user_tenant.date_of_birth, "year", None),
        "height": user_tenant.height,
        "weight": user_tenant.weight,
        "treatments": treatments_wrs,
    }

    user_client.update_user_client(basic_info)
    db.commit()


def get_basic_information(current_user: CurrentUser, db: Session) -> UserInfo:
    user: UserModel | None = db.query(UserModel).filter(UserModel.id == current_user.user_id).first()
    if not user:
        raise NotFoundException(USER_NOT_FOUND)

    tenant_id = current_user.tenant.id
    user_tenant = db.execute(
        select(UserTenantModel)
        .where(UserTenantModel.user_id == current_user.user_id, UserTenantModel.tenant_id == tenant_id)
        .options(joinedload(UserTenantModel.role))
    ).scalar_one_or_none()

    if not user_tenant:
        raise NotFoundException(USER_NOT_FOUND)

    treatments: List[TreatmentBasicInfo] = []

    user_treatments = (
        db.execute(
            select(UserTreatmentModel).where(
                UserTreatmentModel.user_id == user.id,
                UserTreatmentModel.tenant_id == user_tenant.tenant.id,
            )
        )
        .scalars()
        .all()
    )

    for treatment in user_treatments:
        treatments.append(
            TreatmentBasicInfo(
                id=treatment.treatment_uuid,
                name=treatment.treatment_name,
                occurrence_date=treatment.occurrence_date,
                protocol_status=calculate_protocol_status(treatment),
            )
        )
    return UserInfo(
        phone_number="" if user.phone == PHONE_DEFAULT else user.phone,
        join_via=user.join_method.upper() if user.join_method else "",
        name=user.user_name or "",
        date_of_birth=user_tenant.date_of_birth,
        gender=user_tenant.gender or "",
        height=user_tenant.height or 0.0,
        weight=user_tenant.weight or 0.0,
        treatments=treatments,
        is_changed=user_tenant.is_changed,
    )


def create_bmi_history(current_user: CurrentUser, height: float, weight: float, db: Session):
    current_time = datetime.now(timezone.utc)
    new_record = HealthHistoryModel(
        user_id=current_user.user_id,
        tenant_id=current_user.tenant.id,
        metric_primary=height,
        metric_secondary=weight,
        type=HealthHistoryType.BMI,
        month=current_time.strftime("%Y-%m"),
        created_at=current_time,
        updated_at=current_time,
    )
    db.add(new_record)
    db.commit()


def apply_protocol(apply_protocol_request: ApplyProtocol, current_user: CurrentUser, db: Session):
    user = db.execute(select(UserModel).where(UserModel.id == current_user.user_id)).scalar_one_or_none()
    if not user:
        raise NotFoundException(USER_NOT_FOUND)
    update_member_status_by_protocol(apply_protocol_request, user, current_user.tenant.id, True, db)


def update_member_status_by_protocol(
    apply_protocol_request: ApplyProtocol, user: UserModel, tenant_id: str, is_apply: bool, db: Session
):
    current_time = datetime.now(timezone.utc)
    treatment_id = PROTOCOL_TYPE["TKRA"]["treatment_id"]
    duration_days = PROTOCOL_TYPE["TKRA"]["duration_days"]
    if apply_protocol_request.treatment_id == treatment_id:
        occurrence_date = apply_protocol_request.occurrence_date
        days_since_surgery = max(0, (current_time.date() - occurrence_date).days)
        protocol_duration = duration_days
        if is_apply or days_since_surgery <= protocol_duration:
            user.member_status = MemberStatus.REHAB.name
        else:
            user.member_status = MemberStatus.GENERAL.name
        user.changed_status_at = current_time

        treatment_model = db.execute(
            select(UserTreatmentModel).where(
                UserTreatmentModel.user_id == user.id,
                UserTreatmentModel.tenant_id == tenant_id,
                UserTreatmentModel.treatment_uuid == treatment_id,
            )
        ).scalar_one_or_none()

        if treatment_model:
            half_year_limit_date = occurrence_date + timedelta(days=180)

            protocol_end_date = occurrence_date + timedelta(days=protocol_duration)
            current_date = current_time.date()
            if is_apply or days_since_surgery <= protocol_duration or current_time.date() > half_year_limit_date:
                treatment_model.applied_at = current_time
            elif protocol_end_date <= current_date <= half_year_limit_date:
                treatment_model.applied_at = None
        db.commit()


def calculate_protocol_status(treatment) -> str:
    treatment_id = PROTOCOL_TYPE["TKRA"]["treatment_id"]
    protocol_duration = PROTOCOL_TYPE["TKRA"]["duration_days"]

    if treatment.treatment_uuid != treatment_id or not treatment.occurrence_date:
        return ""

    if not treatment.applied_at:
        return ProtocolStatus.APPLY.name

    current_date = datetime.now(timezone.utc).date()
    start_date = treatment.applied_at.date()
    protocol_end_date = treatment.occurrence_date + timedelta(days=protocol_duration)
    half_year_limit_date = treatment.occurrence_date + timedelta(days=180)

    status = ""
    if protocol_end_date <= start_date <= half_year_limit_date:
        status = ProtocolStatus.IN_PROGRESS.name
        end_date = start_date + timedelta(days=1)
        if current_date >= end_date:
            status = ProtocolStatus.COMPLETED.name
    elif protocol_end_date > start_date:
        status = ProtocolStatus.IN_PROGRESS.name

    return status


def update_member_status_by_treatment(
    user_id: str,
    tenant_id: str,
    user: UserModel,
    db: Session,
):
    treatment_protocol = (
        db.execute(
            select(UserTreatmentModel).where(
                UserTreatmentModel.user_id == user_id,
                UserTreatmentModel.tenant_id == tenant_id,
            )
        )
        .scalars()
        .all()
    )

    for item in treatment_protocol:
        protocol = ApplyProtocol(
            treatment_id=item.treatment_uuid,
            occurrence_date=item.occurrence_date,
        )
        update_member_status_by_protocol(protocol, user, tenant_id, False, db)


def create_user_access_log(
    request: CreateAccessLog,
    current_user: CurrentUser,
    db: Session,
):
    time_zone = COUNTRY_CODE_TO_TIMEZONE.get(int(request.country_code) if request.country_code else None)
    access_log = AccessLogModel(
        user_id=current_user.user_id,
        tenant_id=current_user.tenant.id,
        app_os=request.app_os,
        app_version=request.app_version,
        app_model=request.app_model,
        country_code=request.country_code,
        time_zone=time_zone,
        start_at=request.start_at,
        end_at=request.end_at,
    )
    db.add(access_log)
    db.commit()


def create_device_token(
    request: CreateDeviceToken,
    current_user: CurrentUser,
    db: Session,
):

    device_token_exists = db.scalar(select(exists().where(UserDeviceModel.device_token == request.device_token)))
    if device_token_exists:
        return

    current_time = datetime.now(timezone.utc)
    db.add(
        UserDeviceModel(
            user_id=current_user.user_id,
            tenant_id=current_user.tenant.id,
            device_token=request.device_token,
            created_at=current_time,
            updated_at=current_time,
        )
    )
    db.commit()


def request_otp_withdraw(
    current_user: CurrentUser,
    db: Session,
):
    user_id = current_user.user_id
    tenant_id = current_user.tenant.id
    phone = current_user.phone

    country_code_log = db.execute(
        select(AccessLogModel.country_code)
        .where(
            AccessLogModel.user_id == user_id,
            AccessLogModel.tenant_id == tenant_id,
        )
        .order_by(AccessLogModel.start_at.desc())
        .limit(1)
    ).scalar_one_or_none()

    country_code = country_code_log or ""

    otp = OTP_DEFAULT
    if not settings.IS_SANDBOX and phone not in ROOT_PHONE.values():
        otp = str(random.randint(1000, 9999))
        wrs_auth.sent_otp(current_user.phone, country_code, otp)

    expires_at = datetime.now(timezone.utc) + timedelta(seconds=OTP_EXPIRY_SECONDS)

    otp_store[phone] = (otp, expires_at)

    user_model = db.execute(select(UserModel).where(UserModel.id == user_id)).scalar_one_or_none()
    user_model.otp = otp
    db.commit()


def verify_otp_and_withdraw(
    request: OtpVerifyWithdraw,
    current_user: CurrentUser,
    db: Session,
):
    user_id = current_user.user_id
    phone = current_user.phone
    otp = request.otp

    record = otp_store.get(phone)
    if not record:
        raise NoDataException(OTP_EXPIRED_NOT_FOUND)

    current_time = datetime.now(timezone.utc)
    stored_otp, expires_at = record
    if current_time > expires_at:
        otp_store.pop(phone, None)
        raise NoDataException(OTP_EXPIRED)

    user_model = db.execute(select(UserModel).where(UserModel.id == user_id)).scalar_one_or_none()
    if not user_model:
        raise NotFoundException(USER_NOT_FOUND)

    count = otp_attempts.get(phone, 0)
    if user_model.otp != otp:
        count += 1
        otp_attempts[phone] = count

        if count < MAX_ATTEMPTS:
            raise WrongOtpException(WRONG_OTP_INPUT_WITHDRAW.format(ATTEMPT=count), ErrorCode.WRONG_OTP_INPUT)
        else:
            raise WrongOtpException(WRONG_OTP_INPUT_WITHDRAW.format(ATTEMPT=MAX_ATTEMPTS), ErrorCode.WRONG_OTP_INPUT)

    otp_attempts.pop(phone, None)
    otp_store.pop(phone, None)

    user_model.is_active = False
    user_model.phone = PHONE_DEFAULT
    user_model.member_status = MemberStatus.WITHDRAWN.name
    user_model.changed_status_at = current_time
    user_model.deleted_at = current_time

    db.commit()
