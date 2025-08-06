import uuid as uuid_pkg
from datetime import date, datetime, timezone
from typing import List

from sqlalchemy import func, select
from sqlalchemy.orm import Session
from starlette import status

from src.api.auth.auth import get_permissions_basic_info_user
from src.api.auth.schemas.auth_schemas import CurrentUser
from src.api.v1.cms.service.member.schemas.member_setting_schema import (
    CreateMember,
    MemberFilterParams,
    MemberInfo,
    SurgeryItem,
    TenantMember,
)
from src.api.v1.exercise.schemas import convert_date_to_utc_z
from src.core.commons.error_message_commons import (
    DUPLICATE_PHONE_NUMBER,
    INVALID_MEMBER_STATUS,
    INVALID_OPERATING_SYSTEM,
)
from src.core.commons.response_commons import Message, PaginatedResponse
from src.core.configs import settings
from src.core.constants.path_constants import APP_STORE_URL
from src.core.enums.enums import (
    CountryCode,
    MemberStatus,
    OperatingSystem,
    Role,
    SearchType,
)
from src.core.exception.application_exceptions import ValidationException
from src.core.models.models import (
    AccessLogModel,
    RoleModel,
    TenantModel,
    UserModel,
    UserTenantModel,
    UserTenantPermissionModel,
    UserTreatmentModel,
)
from src.wrs.api import user_client, wrs_auth


def get_members_info(request: MemberFilterParams, current_user: CurrentUser, db: Session) -> PaginatedResponse:
    current_time = datetime.now(timezone.utc)
    page = request.page
    size = request.size
    skip = (page - 1) * size

    query = select(UserTenantModel).join(UserModel).where(UserModel.id != current_user.user_id)

    if request.from_date and request.to_date:
        query = query.where(func.date(UserModel.created_at).between(request.from_date, request.to_date))

    if request.gender:
        query = query.where(UserTenantModel.gender == request.gender.value)

    if request.status:
        query = query.where(UserModel.member_status == request.status.upper())

    if request.app_os:
        if request.app_os.upper() not in [e.name for e in OperatingSystem]:
            raise ValidationException(message=INVALID_OPERATING_SYSTEM)

    if request.status:
        if request.status.upper() not in [e.name for e in MemberStatus]:
            raise ValidationException(message=INVALID_MEMBER_STATUS)

    user_list = db.execute(query).scalars().all()

    members_info = []
    for item in user_list:
        user_id = item.user_id
        tenant_id = item.tenant_id
        member = item.user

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
        elif member.phone == "":
            member_status = MemberStatus.WITHDRAWN.name
        elif not member.member_status:
            member_status = MemberStatus.GENERAL.name

        if member.member_status != member_status:
            member.member_status = member_status
            db.add(member)

        member_info = MemberInfo(
            id=user_id if user_id else "",
            phone=member.phone,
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

    if request.app_os is not None:
        if request.app_os.upper() == OperatingSystem.OTHERS:
            members_info = list(filter(lambda x: x.app_os not in (OperatingSystem.ANDROID, OperatingSystem.IOS), members_info))
        else:
            members_info = list(filter(lambda x: x.app_os == request.app_os.upper(), members_info))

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

    db.commit()

    if not settings.IS_SANDBOX and request.is_send_invitation and request.message_invitation is not None:
        send_message_to_member(request.phone, request.country_code, request.message_invitation)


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

    body = message.format(
        link=APP_STORE_URL,
    )
    params = {
        "body": body,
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
