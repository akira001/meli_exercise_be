from sqlalchemy import select
from sqlalchemy.orm import Session, joinedload

from src.api.auth.schemas.auth_schemas import CurrentUser
from src.api.v1.cms.account.schemas.admin_info_schema import AdminInfo
from src.core.commons.error_message_commons import USER_NOT_FOUND
from src.core.constants.data_constants import PHONE_DEFAULT
from src.core.exception.application_exceptions import NotFoundException
from src.core.models.models import UserTenantModel


def get_admin_information(current_user: CurrentUser, db: Session) -> AdminInfo:
    user_id = current_user.user_id
    tenant_id = current_user.tenant.id
    user_tenant = db.execute(
        select(UserTenantModel)
        .where(UserTenantModel.user_id == user_id, UserTenantModel.tenant_id == tenant_id)
        .options(joinedload(UserTenantModel.role))
    ).scalar_one_or_none()

    if not user_tenant:
        raise NotFoundException(USER_NOT_FOUND)

    user = user_tenant.user

    return AdminInfo(
        phone_number="" if user.phone == PHONE_DEFAULT else user.phone,
        name=user.user_name or "",
        memo=user.memo or "",
        created_at=user.created_at,
    )
