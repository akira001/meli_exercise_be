import uuid as uuid_pkg
from datetime import date, datetime, timedelta, timezone
from typing import List

from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session
from starlette import status

from src.api.auth.auth import get_permissions_basic_info_user
from src.api.auth.schemas.auth_schemas import CurrentUser
from src.api.v1.cms.service.member.schemas.member_setting_schema import (
    BloodPressureMember,
    BloodSugarMember,
    BmiMember,
    CreateMember,
    MemberDetail,
    MemberFilterParams,
    MemberInfo,
    SendInvitation,
    SurgeryItem,
    TenantMember,
)
from src.api.v1.exercise.schemas import convert_date_to_utc_z
from src.api.v1.exercise.services.exercise_services import (
    update_member_status_by_treatment,
)
from src.api.v1.summary.services import (
    calculate_bmi,
    get_blood_pressure_status,
    get_blood_sugar_status,
    get_bmi_status,
)
from src.api.v1.workout.schemas.treatment_schema import Treatment
from src.core.commons.error_message_commons import (
    AT_LEAST_ONE_BLOOD_PRESSURE_MEASUREMENT_REQUIRED,
    AT_LEAST_ONE_BLOOD_SUGAR_MEASUREMENT_REQUIRED,
    DUPLICATE_PHONE_NUMBER,
    INVALID_MEMBER_STATUS,
    INVALID_OPERATING_SYSTEM,
    USER_NOT_FOUND,
)
from src.core.commons.message_commons import SMS_REGISTER_MEMBER
from src.core.commons.response_commons import Message, PaginatedResponse
from src.core.configs import settings
from src.core.constants.data_constants import MONTH_FORMAT, PHONE_DEFAULT, ROOT_PHONE
from src.core.constants.protocol_constants import PROTOCOL_TYPE
from src.core.enums.enums import (
    BloodPressureStatus,
    BloodSugarStatus,
    BloodSugarType,
    BMIStatus,
    CountryCode,
    HealthHistoryType,
    MemberStatus,
    OperatingSystem,
    Role,
    SearchType,
)
from src.core.exception.application_exceptions import (
    NotFoundException,
    ValidationException,
)
from src.core.models.models import (
    AccessLogModel,
    HealthHistoryModel,
    RoleModel,
    TenantModel,
    UserModel,
    UserTenantModel,
    UserTenantPermissionModel,
    UserTreatmentModel,
)
from src.wrs.api import treatment as treatment_service
from src.wrs.api import user_client, wrs_auth


def get_members_info(request: MemberFilterParams, current_user: CurrentUser, db: Session) -> PaginatedResponse:
    current_time = datetime.now(timezone.utc)
    page = request.page
    size = request.size
    skip = (page - 1) * size

    query = (
        select(UserTenantModel)
        .join(UserModel)
        .where(UserModel.id != current_user.user_id, UserTenantModel.role_id == Role.USER_PLAYER.value[0])
        .order_by(UserModel.created_at.desc())
    )

    if request.from_date and request.to_date:
        query = query.where(func.date(UserModel.created_at).between(request.from_date, request.to_date))

    if request.gender:
        query = query.where(UserTenantModel.gender == request.gender.value)

    if request.status:
        status_list = [st.strip().upper() for st in request.status.split(",") if st.strip()]
        valid_status = {e.name for e in MemberStatus}
        if not set(status_list).issubset(valid_status):
            raise ValidationException(message=INVALID_MEMBER_STATUS)
        query = query.where(UserModel.member_status.in_(status_list))

    app_os_list = []
    if request.app_os:
        app_os_list = [os.strip().upper() for os in request.app_os.split(",") if os.strip()]
        valid_os = {e.name for e in OperatingSystem}
        if not set(app_os_list).issubset(valid_os):
            raise ValidationException(message=INVALID_OPERATING_SYSTEM)

    user_list = db.execute(query).scalars().all()

    members_info = []
    for item in user_list:
        user_id = item.user_id
        tenant_id = item.tenant_id
        member = item.user
        member_phone = "" if member.phone == PHONE_DEFAULT else member.phone

        access_log = db.execute(
            select(AccessLogModel)
            .where(
                AccessLogModel.user_id == user_id,
                AccessLogModel.tenant_id == tenant_id,
            )
            .order_by(AccessLogModel.start_at.desc())
            .limit(1)
        ).scalar_one_or_none()

        last_login = None
        app_version = ""
        app_os = ""
        country_code = ""
        if access_log:
            last_login = access_log.start_at
            app_version = access_log.app_version if access_log.app_version else ""
            app_os = access_log.app_os.upper() if access_log.app_os else ""
            country_code = access_log.country_code if access_log.country_code else ""

        treatments = (
            db.execute(
                select(UserTreatmentModel).where(UserTreatmentModel.user_id == user_id, UserTreatmentModel.tenant_id == tenant_id)
            )
            .scalars()
            .all()
        )

        surgeries = (
            [
                SurgeryItem(id=treat.treatment_uuid, name=treat.treatment_name, occurrence_date=treat.occurrence_date)
                for treat in treatments
            ]
            if treatments
            else []
        )

        member_status = member.member_status or ""
        if last_login and (current_time.date() - last_login.date()).days > 365:
            member_status = MemberStatus.DORMANT.name
        elif member.phone == PHONE_DEFAULT:
            member_status = MemberStatus.WITHDRAWN.name
        elif not member.member_status:
            member_status = MemberStatus.GENERAL.name

        if member.member_status != member_status:
            member.member_status = member_status
            db.add(member)

        member_info = MemberInfo(
            id=user_id if user_id else "",
            phone=member_phone,
            name=member.user_name if member.user_name else "",
            gender=item.gender if item.gender else "",
            date_of_birth=item.date_of_birth if item.date_of_birth is not None else None,
            age=((current_time.date() - item.date_of_birth).days // 365) if item.date_of_birth else 0,
            country_code=country_code,
            app_os=app_os,
            app_version=app_version,
            surgeries=surgeries,
            belong_id=tenant_id if tenant_id else "",
            belong_name=item.tenant.name,
            last_login=last_login,
            status=member_status,
            join_via=member.join_method + " (" + item.tenant.name + ")" if member.join_method else "",
            created_at=member.created_at,
        )
        members_info.append(member_info)

    db.commit()

    if app_os_list:
        if OperatingSystem.OTHERS.name in app_os_list:
            members_info = list(
                filter(lambda x: x.app_os not in (OperatingSystem.ANDROID.name, OperatingSystem.IOS.name), members_info)
            )
        else:
            members_info = list(filter(lambda x: x.app_os in app_os_list, members_info))

    if request.is_surgery is not None:
        members_info = list(filter(lambda x: bool(x.surgeries) if request.is_surgery else not x.surgeries, members_info))

    if request.search_type is not None and request.search_value is not None:
        members_info = _apply_search_filters(members_info, request)

    total_count = len(members_info)
    start_index = skip
    end_index = skip + size
    members_info_final = members_info[start_index:end_index]

    return PaginatedResponse(
        message=Message(code=status.HTTP_200_OK),
        page=page,
        size=size,
        total=total_count,
        data=members_info_final,
    )


def create_member(request: CreateMember, current_user: CurrentUser, db: Session):
    user_exist = (
        db.execute(
            select(func.count(UserModel.id)).where(
                UserModel.phone == request.phone,
            )
        ).scalar_one()
        > 0
    )
    if user_exist:
        raise ValidationException(message=DUPLICATE_PHONE_NUMBER)

    current_time = datetime.now(timezone.utc)
    user_id = str(uuid_pkg.uuid4())
    tenant_id = request.belong_id

    user_model = UserModel(
        id=user_id,
        phone=request.phone,
        user_name=request.name,
        is_active=True,
        member_status=request.status.upper(),
        join_method=request.join_via.upper(),
        created_by=current_user.user_id,
        created_at=current_time,
        updated_at=current_time,
    )
    db.add(user_model)

    role = db.query(RoleModel).filter(RoleModel.id == Role.USER_PLAYER.value[0]).first()

    user_tenant_model = UserTenantModel(
        user_id=user_id,
        tenant_id=tenant_id,
        role_id=str(role.id),
        date_of_birth=request.date_of_birth,
        gender=request.gender.value,
        weight=request.weight,
        height=request.height,
    )
    db.add(user_tenant_model)

    if request.weight and request.height:
        bmi = BmiMember(
            current_weight=request.weight,
            current_height=request.height,
        )
        create_bmi_member(bmi, user_id, tenant_id, current_time, db)

    user_tenant_permissions = []
    permissions = get_permissions_basic_info_user(role, db)
    for permission in permissions:
        utp = UserTenantPermissionModel(user_id=user_id, tenant_id=tenant_id, permission_id=permission.id)
        user_tenant_permissions.append(utp)

    db.add_all(user_tenant_permissions)

    treatment_models = [
        UserTreatmentModel(
            user_id=user_id,
            tenant_id=tenant_id,
            treatment_uuid=treatment.id,
            treatment_name=treatment.name,
            occurrence_date=treatment.occurrence_date,
            created_at=current_time,
            updated_at=current_time,
        )
        for treatment in request.surgeries
    ]

    if treatment_models:
        db.add_all(treatment_models)

    user_id_recommendation = create_member_client(
        user_id,
        request.gender,
        user_tenant_model.date_of_birth,
        user_tenant_model.height,
        user_tenant_model.weight,
        treatment_models,
    )
    if user_id_recommendation:
        user_model.user_id_recommendation = user_id_recommendation

    if (
        not settings.IS_SANDBOX
        and request.is_send_invitation
        and request.message_invitation is not None
        and request.phone not in ROOT_PHONE.values()
    ):
        send_message_to_member(request.phone, request.country_code, request.message_invitation)

    update_member_status_by_treatment(user_id, tenant_id, user_model, db)
    db.commit()


def create_member_client(
    user_id: str, gender, date_of_birth: date, height: float, weight: float, treatment_models: List[UserTreatmentModel]
) -> str:
    user_id_recommendation = ""

    basic_info = {
        "userUuid": user_id,
        "gender": str(gender.value),
        "birthyear": date_of_birth.year,
    }

    if height:
        basic_info["height"] = height
    if weight:
        basic_info["weight"] = weight

    client_user = user_client.create_user_client(basic_info)
    if client_user:
        user_id_recommendation = client_user.userUuid

    if treatment_models:
        treatments_wrs = [
            {
                **({"treatmentId": item.treatment_uuid} if item.treatment_uuid else {}),
                "treatmentName": item.treatment_name,
                "treatmentOn": convert_date_to_utc_z(item.occurrence_date),
            }
            for item in treatment_models
        ]
        basic_info["userUuid"] = user_id_recommendation
        basic_info["treatments"] = treatments_wrs
        user_client.update_user_client(basic_info)

    return user_id_recommendation


def send_message_to_member(phone: str, country_code: str | None, message: str):
    if country_code and country_code != CountryCode.KOREAN.value:
        return

    params = {
        "body": message,
        "recipientNo": phone,
    }
    wrs_auth.send_message(params)


def get_tenant_member(tenant_id: str, current_user: CurrentUser, db: Session) -> List[TenantMember]:
    tenant_models = (
        db.execute(select(TenantModel).where((TenantModel.id == tenant_id) | (TenantModel.parent_id == tenant_id)))
        .scalars()
        .all()
    )

    tenant_members = [
        TenantMember(
            id=tenant.id,
            name=tenant.name,
        )
        for tenant in tenant_models
    ]
    return tenant_members


def _apply_search_filters(members_info: List[MemberInfo], request: MemberFilterParams) -> List[MemberInfo]:
    if request.search_type == SearchType.PHONE:
        return list(filter(lambda x: request.search_value in x.phone, members_info))
    elif request.search_type == SearchType.CHANEL:
        return list(filter(lambda x: request.search_value.upper() in x.belong_name.upper(), members_info))
    elif request.search_type == SearchType.SURGERY:
        surgeries_filtered = []
        for info in members_info:
            if info.surgeries:
                matched = list(filter(lambda x: request.search_value.upper() in x.name.upper(), info.surgeries))
                if matched:
                    surgeries_filtered.append(info)
        return surgeries_filtered if surgeries_filtered else members_info

    return members_info


def get_member_by_id(user_id: str, tenant_id: str, current_user: CurrentUser, db: Session) -> MemberDetail:

    user_tenant_model = db.execute(select(UserTenantModel).join(UserModel).where(UserModel.id == user_id)).scalar_one_or_none()
    if not user_tenant_model:
        raise NotFoundException(USER_NOT_FOUND)

    user = user_tenant_model.user
    user_phone = "" if user.phone == PHONE_DEFAULT else user.phone

    last_login = None
    app_os = ""
    app_version = ""
    app_model = ""
    access_log = get_access_log(user_id, tenant_id, db)
    if access_log:
        last_login = access_log.start_at
        app_os = access_log.app_os.upper() if access_log.app_os else ""
        app_version = access_log.app_version if access_log.app_version else ""
        app_model = access_log.app_model if access_log.app_model else ""

    bmi_member = get_bmi_member(user_id, tenant_id, db)
    blood_sugar_member = get_blood_sugar_member(user_id, tenant_id, db)
    blood_pressure_member = get_blood_pressure_member(user_id, tenant_id, db)
    surgeries_member = get_surgeries_member(user_id, tenant_id, db)

    is_apply_protocol = False
    apply_protocol_at = get_changed_status_at(user, last_login)

    if surgeries_member:
        surgery = next(filter(lambda item: item.is_match_protocol, surgeries_member), None)
        if surgery:
            if user.member_status == MemberStatus.REHAB.name:
                is_apply_protocol = True

    return MemberDetail(
        user_id=user_id,
        belong_id=user_tenant_model.tenant_id,
        old_belong_id=user_tenant_model.tenant_id,
        gender=user_tenant_model.gender or "",
        join_via=user.join_method or "",
        is_match_protocol=is_apply_protocol,
        apply_protocol_at=apply_protocol_at,
        name=user.user_name or "",
        date_of_birth=user_tenant_model.date_of_birth or None,
        status=user.member_status or "",
        surgeries=surgeries_member,
        phone=user_phone,
        bmi_data=bmi_member,
        blood_sugar_data=blood_sugar_member,
        blood_pressure_data=blood_pressure_member,
        created_at=user.created_at,
        last_login=last_login,
        app_os=app_os,
        app_version=app_version,
        app_model=app_model,
    )


def get_changed_status_at(user: UserModel, last_login) -> datetime | None:
    result = user.changed_status_at if user.changed_status_at else user.created_at
    if user.member_status.upper() == MemberStatus.DORMANT.name:
        result = last_login + timedelta(365) if last_login else None
    return result


def get_access_log(user_id: str, tenant_id: str, db: Session) -> AccessLogModel | None:
    return db.execute(
        select(AccessLogModel)
        .where(
            AccessLogModel.user_id == user_id,
            AccessLogModel.tenant_id == tenant_id,
        )
        .order_by(AccessLogModel.start_at.desc())
        .limit(1)
    ).scalar_one_or_none()


def get_current_health_history(user_id: str, tenant_id: str, health_type: HealthHistoryType, db: Session) -> HealthHistoryModel:
    return db.execute(
        select(HealthHistoryModel)
        .where(
            HealthHistoryModel.user_id == user_id,
            HealthHistoryModel.tenant_id == tenant_id,
            HealthHistoryModel.type == health_type.value,
        )
        .order_by(desc(HealthHistoryModel.month), desc(HealthHistoryModel.created_at))
        .limit(1)
    ).scalar_one_or_none()


def get_bmi_member(user_id: str, tenant_id: str, db: Session) -> BmiMember:
    current_health_model = get_current_health_history(user_id, tenant_id, HealthHistoryType.BMI, db)
    current_height = None
    current_weight = None
    current_bmi = None
    last_recorded = None
    bmi_category = BMIStatus.NOT_ENTERED
    if current_health_model:
        current_height = current_health_model.metric_primary
        current_weight = current_health_model.metric_secondary
        current_bmi = calculate_bmi(current_weight, current_height)
        bmi_category = get_bmi_status(current_weight, current_height)
        last_recorded = current_health_model.created_at

    return BmiMember(
        bmi_category=bmi_category,
        current_bmi=current_bmi,
        current_height=current_height,
        current_weight=current_weight,
        last_recorded=last_recorded,
    )


def get_blood_sugar_member(user_id: str, tenant_id: str, db: Session) -> BloodSugarMember:
    current_data = get_current_health_history(user_id, tenant_id, HealthHistoryType.BLOOD_SUGAR, db)
    current_after_meal = None
    current_fasting = None
    last_recorded = None
    blood_sugar_category = BloodSugarStatus.NOT_ENTERED
    if current_data:
        current_after_meal = (
            current_data.metric_primary if current_data.metric_primary and current_data.metric_primary > 0 else None
        )
        current_fasting = (
            current_data.metric_secondary if current_data.metric_secondary and current_data.metric_secondary > 0 else None
        )
        last_recorded = current_data.created_at

        if current_after_meal is None and current_fasting is not None:
            blood_sugar_category = get_blood_sugar_status(current_fasting, BloodSugarType.FASTING)
        elif current_fasting is None and current_after_meal is not None:
            blood_sugar_category = get_blood_sugar_status(current_after_meal, BloodSugarType.AFTER_MEAL)
        elif current_after_meal is not None and current_fasting is not None:
            after_meal_status = get_blood_sugar_status(current_after_meal, BloodSugarType.AFTER_MEAL)
            fasting_status = get_blood_sugar_status(current_fasting, BloodSugarType.FASTING)

            priority_order = [
                BloodSugarStatus.NORMAL,
                BloodSugarStatus.HYPOGLYCEMIA,
                BloodSugarStatus.CAUTION,
                BloodSugarStatus.DIABETES_RISK,
                BloodSugarStatus.DIABETES,
            ]
            if priority_order.index(after_meal_status) >= priority_order.index(fasting_status):
                blood_sugar_category = after_meal_status
            else:
                blood_sugar_category = fasting_status

    return BloodSugarMember(
        blood_sugar_category=blood_sugar_category,
        current_after_meal=current_after_meal,
        current_fasting=current_fasting,
        last_recorded=last_recorded,
    )


def get_blood_pressure_member(user_id: str, tenant_id: str, db: Session) -> BloodPressureMember:
    current_data = get_current_health_history(user_id, tenant_id, HealthHistoryType.BLOOD_PRESSURE, db)
    current_systolic = None
    current_diastolic = None
    last_recorded = None
    blood_pressure_category = BloodPressureStatus.NOT_ENTERED
    if current_data:
        current_systolic = current_data.metric_primary
        current_diastolic = current_data.metric_secondary
        blood_pressure_category = get_blood_pressure_status(current_systolic, current_diastolic)
        last_recorded = current_data.created_at

    return BloodPressureMember(
        blood_pressure_category=blood_pressure_category,
        current_systolic=current_systolic,
        current_diastolic=current_diastolic,
        last_recorded=last_recorded,
    )


def get_surgeries_member(user_id: str, tenant_id: str, db: Session) -> List[SurgeryItem]:
    treatments = (
        db.execute(
            select(UserTreatmentModel).where(UserTreatmentModel.user_id == user_id, UserTreatmentModel.tenant_id == tenant_id)
        )
        .scalars()
        .all()
    )
    surgeries = [
        SurgeryItem(
            id=treat.treatment_uuid,
            name=treat.treatment_name,
            occurrence_date=treat.occurrence_date,
            create_at=treat.created_at,
            is_match_protocol=True if treat.treatment_uuid == PROTOCOL_TYPE["TKRA"]["treatment_id"] else False,
            count_days=(datetime.now(timezone.utc).date() - treat.occurrence_date).days if treat.occurrence_date else 0,
        )
        for treat in treatments
    ]
    return surgeries


def update_member(user_id: str, request: MemberDetail, current_user: CurrentUser, db: Session):
    current_time = datetime.now(timezone.utc)
    tenant_id = request.belong_id

    is_changed_tenant = request.old_belong_id != tenant_id
    if is_changed_tenant:
        user_tenant_model = db.execute(
            select(UserTenantModel).where(UserTenantModel.user_id == user_id, UserTenantModel.tenant_id == request.old_belong_id)
        ).scalar_one_or_none()
        if user_tenant_model:
            user_tenant_model.tenant_id = tenant_id
        db.flush()
    else:
        user_tenant_model = db.execute(
            select(UserTenantModel).where(UserTenantModel.user_id == user_id, UserTenantModel.tenant_id == tenant_id)
        ).scalar_one_or_none()

    if not user_tenant_model:
        raise NotFoundException(USER_NOT_FOUND)

    user = user_tenant_model.user

    if request.phone and request.phone != user.phone:
        user_exist = (
            db.execute(
                select(func.count(UserModel.id)).where(
                    UserModel.phone == request.phone,
                )
            ).scalar_one()
            > 0
        )
        if user_exist:
            raise ValidationException(message=DUPLICATE_PHONE_NUMBER)

    user.phone = request.phone if request.phone else PHONE_DEFAULT
    user.user_name = request.name
    user.member_status = request.status.upper()
    user.join_method = request.join_via.upper()
    user.updated_at = current_time
    db.add(user)

    user_tenant_model.gender = request.gender.upper()
    user_tenant_model.date_of_birth = request.date_of_birth
    user_tenant_model.height = request.bmi_data.current_height if request.bmi_data else None
    user_tenant_model.weight = request.bmi_data.current_weight if request.bmi_data else None
    db.add(user_tenant_model)

    create_surgery_member(request.surgeries, user_id, tenant_id, current_time, user, db)
    create_bmi_member(request.bmi_data, user_id, tenant_id, current_time, db)
    create_blood_sugar_member(request.blood_sugar_data, user_id, tenant_id, current_time, db)
    create_blood_pressure_member(request.blood_pressure_data, user_id, tenant_id, current_time, db)

    db.commit()


def create_surgery_member(
    request_treatment: List[SurgeryItem], user_id: str, tenant_id: str, current_time: datetime, user: UserModel, db: Session
):
    new_models = []
    if not request_treatment:
        db.query(UserTreatmentModel).filter(
            UserTreatmentModel.user_id == user_id, UserTreatmentModel.tenant_id == tenant_id
        ).delete(synchronize_session="fetch")
    else:
        treatment_models = (
            db.execute(
                select(UserTreatmentModel).where(UserTreatmentModel.user_id == user_id, UserTreatmentModel.tenant_id == tenant_id)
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

        for item in request_treatment:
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
    db.commit()
    update_member_status_by_treatment(user_id, tenant_id, user, db)


def create_bmi_member(request_bmi: BmiMember, user_id: str, tenant_id: str, current_time: datetime, db: Session):
    if request_bmi:
        current_height = request_bmi.current_height
        current_weight = request_bmi.current_weight
        new_record = HealthHistoryModel(
            user_id=user_id,
            tenant_id=tenant_id,
            metric_primary=current_height,
            metric_secondary=current_weight,
            type=HealthHistoryType.BMI,
            month=current_time.strftime(MONTH_FORMAT),
            created_at=current_time,
            updated_at=current_time,
        )
        db.add(new_record)


def create_blood_sugar_member(
    request_blood_sugar: BloodSugarMember, user_id: str, tenant_id: str, current_time: datetime, db: Session
):
    if not request_blood_sugar:
        return

    if request_blood_sugar and not request_blood_sugar.current_after_meal and not request_blood_sugar.current_fasting:
        raise NotFoundException(AT_LEAST_ONE_BLOOD_SUGAR_MEASUREMENT_REQUIRED)

    new_record = HealthHistoryModel(
        user_id=user_id,
        tenant_id=tenant_id,
        metric_primary=request_blood_sugar.current_after_meal,
        metric_secondary=request_blood_sugar.current_fasting,
        type=HealthHistoryType.BLOOD_SUGAR,
        month=current_time.strftime(MONTH_FORMAT),
        created_at=current_time,
        updated_at=current_time,
    )
    db.add(new_record)
    db.commit()


def create_blood_pressure_member(
    request_blood_pressure: BloodPressureMember, user_id: str, tenant_id: str, current_time: datetime, db: Session
):
    if not request_blood_pressure:
        return

    if request_blood_pressure and not request_blood_pressure.current_systolic and not request_blood_pressure.current_diastolic:
        raise NotFoundException(AT_LEAST_ONE_BLOOD_PRESSURE_MEASUREMENT_REQUIRED)

    new_record = HealthHistoryModel(
        user_id=user_id,
        tenant_id=tenant_id,
        metric_primary=request_blood_pressure.current_systolic,
        metric_secondary=request_blood_pressure.current_diastolic,
        type=HealthHistoryType.BLOOD_PRESSURE,
        month=current_time.strftime(MONTH_FORMAT),
        created_at=current_time,
        updated_at=current_time,
    )
    db.add(new_record)
    db.commit()


def resend_invitation(request: SendInvitation, current_user, db: Session):
    if not settings.IS_SANDBOX and request.phone not in ROOT_PHONE.values():
        body = SMS_REGISTER_MEMBER.format(
            name=request.name,
            app_store_url=settings.APP_STORE_URL or "",
            google_play_url=settings.GOOGLE_PLAY_URL or "",
        )
        params = {
            "body": body,
            "recipientNo": request.phone,
        }
        wrs_auth.send_message(params)


def get_treatments(current_user, db: Session) -> List[Treatment]:
    return treatment_service.get_treatment()
