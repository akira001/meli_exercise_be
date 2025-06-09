from sqlalchemy.orm import Session, joinedload

from src.api.auth.schemas.auth_schemas import CurrentUser
from src.api.v1.exercise.schemas.exercise_schemas import BasicInformation
from src.core.commons.error_message_commons import USER_NOT_FOUND
from src.core.enums.enums import Gender
from src.core.exception.application_exceptions import NotFoundException
from src.core.models.models import User, UserTenant
from src.wrs.api import user_client
from src.wrs.schemas.user_schemas import UserBasicInfoWRS


def save_basic_information(
    basic_info_request: BasicInformation,
    api_key: str,
    current_user: CurrentUser,
    db: Session,
):
    user: User | None = db.query(User).filter(User.id == current_user.user_id).first()
    if not user:
        raise NotFoundException(USER_NOT_FOUND)

    user.user_name = basic_info_request.name

    user_tenant: UserTenant | None = (
        db.query(UserTenant)
        .filter(
            UserTenant.user_id == current_user.user_id, UserTenant.tenant_id == api_key
        )
        .options(joinedload(UserTenant.role))
        .first()
    )
    if not user_tenant:
        raise NotFoundException(USER_NOT_FOUND)

    user_tenant.birth_year = basic_info_request.birth_year
    user_tenant.gender = basic_info_request.gender.value
    user_tenant.height = basic_info_request.height
    user_tenant.weight = basic_info_request.weight

    db.add(user_tenant)

    gender = Gender.MALE if basic_info_request.gender == Gender.MALE else Gender.FEMALE

    wrs_basic_info = UserBasicInfoWRS(
        userUuid=current_user.user_id,
        gender=str(gender.value),
        birthyear=basic_info_request.birth_year,
        height=basic_info_request.height,
        weight=basic_info_request.weight,
    )

    client_user = user_client.create_user_client(wrs_basic_info)
    if client_user:
        user.user_id_recommendation = client_user.userUuid
        db.add(user)
    db.commit()
