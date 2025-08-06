from datetime import datetime, timezone
from typing import Callable, List

from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from src.api.auth.schemas.auth_schemas import CurrentUser
from src.api.v1.exercise.schemas import convert_date_to_utc_z
from src.api.v1.exercise.schemas.exercise_schemas import (
    BasicInformation,
    BasicInformationUpdate,
    TreatmentBasicInfo,
    UserInfor,
)
from src.core.commons.error_message_commons import (
    MISSING_SENT_BASIC_INFO,
    USER_NOT_FOUND,
)
from src.core.constants.data_constants import PHONE_DEFAULT
from src.core.enums.enums import Gender, HealthHistoryType
from src.core.exception.application_exceptions import NotFoundException
from src.core.models.models import (
    HealthHistoryModel,
    UserModel,
    UserTenantModel,
    UserTreatmentModel,
)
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

    client_user = user_client.create_user_client(wrs_basic_info.model_dump())
    if client_user:
        user.user_id_recommendation = client_user.userUuid
        db.add(user)

    create_bmi_history(current_user, basic_info_request.height, basic_info_request.weight, db)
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

    if "name" in basic_info_request.model_fields_set:
        user.user_name = basic_info_request.name

    user_tenant = db.execute(
        select(UserTenantModel)
        .where(UserTenantModel.user_id == current_user.user_id, UserTenantModel.tenant_id == api_key)
        .options(joinedload(UserTenantModel.role))
    ).scalar_one_or_none()

    if not user_tenant:
        raise NotFoundException(USER_NOT_FOUND)

    user_tenant_upsert_data: dict[str, Callable[[UserTenantModel, BasicInformationUpdate], None]] = {
        "date_of_birth": lambda model, req: setattr(model, "date_of_birth", req.date_of_birth),
        "gender": lambda model, req: setattr(model, "gender", req.gender.value),
        "height": lambda model, req: setattr(model, "height", req.height),
        "weight": lambda model, req: setattr(model, "weight", req.weight),
    }

    for key in basic_info_request.model_fields_set & user_tenant_upsert_data.keys():
        user_tenant_upsert_data[key](user_tenant, basic_info_request)

    if "height" in basic_info_request.model_fields_set or "weight" in basic_info_request.model_fields_set:
        create_bmi_history(current_user, user_tenant.height, user_tenant.weight, db)

    new_models = []
    if "treatments" in basic_info_request.model_fields_set:
        if not basic_info_request.treatments:
            db.query(UserTreatmentModel).filter(
                UserTreatmentModel.user_id == user.id, UserTreatmentModel.tenant_id == user_tenant.tenant.id
            ).delete(synchronize_session="fetch")
        else:
            treatment_models = (
                db.execute(
                    select(UserTreatmentModel).where(
                        UserTreatmentModel.user_id == user.id, UserTreatmentModel.tenant_id == user_tenant.tenant.id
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
                                user_id=user.id,
                                tenant_id=user_tenant.tenant.id,
                                treatment_uuid=treatment_uuid,
                                treatment_name=item.name,
                                occurrence_date=item.occurrence_date,
                            )
                        )

            uuids_to_delete = [uuid for uuid in existing_treatments.keys() if uuid not in request_treatment_ids]
            if uuids_to_delete:
                db.query(UserTreatmentModel).filter(
                    UserTreatmentModel.user_id == user.id,
                    UserTreatmentModel.tenant_id == user_tenant.tenant.id,
                    UserTreatmentModel.treatment_uuid.in_(uuids_to_delete),
                ).delete(synchronize_session="fetch")

            if treatment_other and not has_other_treatment:
                db.query(UserTreatmentModel).filter(
                    UserTreatmentModel.user_id == user.id,
                    UserTreatmentModel.tenant_id == user_tenant.tenant.id,
                    UserTreatmentModel.treatment_uuid.is_(None),
                ).delete(synchronize_session="fetch")

    if new_models:
        db.add_all(new_models)

    treatment_requests = basic_info_request.treatments if basic_info_request.treatments else []
    if "treatments" not in basic_info_request.model_fields_set:
        treatment_models = (
            db.execute(
                select(UserTreatmentModel).where(
                    UserTreatmentModel.user_id == user.id, UserTreatmentModel.tenant_id == user_tenant.tenant.id
                )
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


def get_basic_information(api_key: str, current_user: CurrentUser, db: Session) -> UserInfor:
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
    return UserInfor(
        phone_number="" if user.phone == PHONE_DEFAULT else user.phone,
        name=user.user_name or "",
        date_of_birth=user_tenant.date_of_birth,
        gender=user_tenant.gender or "",
        height=user_tenant.height or 0.0,
        weight=user_tenant.weight or 0.0,
        treatments=treatments,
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
