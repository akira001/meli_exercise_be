from typing import List

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from src.api.auth.schemas.auth_schemas import CurrentUser
from src.api.v1.exercise.schemas import convert_date_to_utc_z
from src.api.v1.exercise.schemas.exercise_schemas import (
    BasicInformation,
    BasicInformationUpdate,
    TreatmentBasicInfo,
)
from src.core.commons.error_message_commons import (
    MISSING_SENT_BASIC_INFO,
    USER_NOT_FOUND,
)
from src.core.enums.enums import Gender
from src.core.exception.application_exceptions import NotFoundException
from src.core.models.models import UserModel, UserTenantModel, UserTreatmentModel
from src.wrs.api import user_client
from src.wrs.schemas.user_schemas import UserBasicInfoWRS


def save_basic_information(
    basic_info_request: BasicInformation,
    api_key: str,
    current_user: CurrentUser,
    db: Session,
):
    user: UserModel | None = db.query(UserModel).filter(UserModel.id == current_user.user_id).first()
    if not user:
        raise NotFoundException(USER_NOT_FOUND)

    user.user_name = basic_info_request.name

    user_tenant: UserTenantModel | None = (
        db.query(UserTenantModel)
        .filter(
            UserTenantModel.user_id == current_user.user_id,
            UserTenantModel.tenant_id == api_key,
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

    db.add(user_tenant)

    gender = Gender.MALE if basic_info_request.gender == Gender.MALE else Gender.FEMALE

    wrs_basic_info = UserBasicInfoWRS(
        userUuid=current_user.user_id,
        gender=str(gender.value),
        birthyear=basic_info_request.date_of_birth.year,
        height=basic_info_request.height,
        weight=basic_info_request.weight,
    )

    client_user = user_client.create_user_client(wrs_basic_info)
    if client_user:
        user.user_id_recommendation = client_user.userUuid
        db.add(user)
    db.commit()


def update_basic_information(
    basic_info_request: BasicInformationUpdate,
    api_key: str,
    current_user: CurrentUser,
    db: Session,
):
    user = db.execute(select(UserModel).where(UserModel.id == current_user.user_id)).scalar_one_or_none()

    if not user:
        raise NotFoundException(USER_NOT_FOUND)

    if not user.user_id_recommendation:
        raise NotFoundException(MISSING_SENT_BASIC_INFO)

    user.user_name = basic_info_request.name or user.user_name

    user_tenant = db.execute(
        select(UserTenantModel)
        .where(UserTenantModel.user_id == current_user.user_id, UserTenantModel.tenant_id == api_key)
        .options(joinedload(UserTenantModel.role))
    ).scalar_one_or_none()

    if not user_tenant:
        raise NotFoundException(USER_NOT_FOUND)

    user_tenant.date_of_birth = basic_info_request.date_of_birth or user_tenant.date_of_birth
    user_tenant.gender = basic_info_request.gender.value if basic_info_request.gender else user_tenant.gender
    user_tenant.height = basic_info_request.height or user_tenant.height
    user_tenant.weight = basic_info_request.weight or user_tenant.weight

    db.query(UserTreatmentModel).filter(
        UserTreatmentModel.user_id == user.id, UserTreatmentModel.tenant_id == user_tenant.tenant.id
    ).delete(synchronize_session="fetch")

    treatment_requests: List[TreatmentBasicInfo] = basic_info_request.treatments or []

    new_models = []
    for item in treatment_requests:
        new_models.append(
            UserTreatmentModel(
                user_id=user.id,
                tenant_id=user_tenant.tenant.id,
                treatment_uuid=item.id,
                treatment_name=item.name,
                occurrence_date=item.occurrence_date,
            )
        )

    if new_models:
        db.add_all(new_models)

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


def get_basic_information(api_key: str, current_user: CurrentUser, db: Session) -> BasicInformation:
    user: UserModel | None = db.query(UserModel).filter(UserModel.id == current_user.user_id).first()
    if not user:
        raise NotFoundException(USER_NOT_FOUND)

    user_tenant = db.execute(
        select(UserTenantModel)
        .where(UserTenantModel.user_id == current_user.user_id, UserTenantModel.tenant_id == api_key)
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
            )
        )

    return BasicInformation(
        name=user.user_name,
        date_of_birth=user_tenant.date_of_birth,
        gender=Gender.MALE if user_tenant.gender == Gender.MALE.value else Gender.FEMALE,
        height=user_tenant.height,
        weight=user_tenant.weight,
        treatments=treatments,
    )
