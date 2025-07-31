from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from src.api.v1.cms.account.schemas.account_setting_schema import (
    CreateAccount,
    FilterParams,
    UpdateAccount,
)
from src.api.v1.cms.account.services import account_setting_service
from src.core.commons.response_commons import CommonResponse, Message, PaginatedResponse
from src.core.constants.path_constants import (
    ACCOUNT_SETTING,
    ADMIN,
    INIT_PERMISSION_TABLE,
    PERMISSION_MAPPING,
    V1,
)
from src.core.constants.path_variable_constants import USER_ID
from src.core.database import get_db
from src.core.enums.enums import Action, Feature
from src.deps.deps import require_permission

router = APIRouter(prefix=ADMIN + V1 + ACCOUNT_SETTING, tags=["workout"])


@router.get("", response_model=PaginatedResponse)
def get_accounts(
    request: FilterParams = Depends(),
    current_user=Depends(require_permission(Feature.ACCOUNT_SETTING.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    return account_setting_service.get_accounts_by_service(request, current_user, db)


@router.get(PERMISSION_MAPPING, response_model=CommonResponse)
def get_permission_mapping(
    current_user=Depends(require_permission(Feature.ACCOUNT_SETTING.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=account_setting_service.get_permission_mapping_by_service(current_user, db),
        success=True,
    )


@router.post("", response_model=CommonResponse)
def create(
    request: CreateAccount,
    current_user=Depends(require_permission(Feature.ACCOUNT_SETTING.name, Action.UPDATE.name)),
    db: Session = Depends(get_db),
):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=account_setting_service.create_account_by_service(request, current_user, db),
        success=True,
    )


@router.get(INIT_PERMISSION_TABLE, response_model=CommonResponse)
def init_permission_table(
    current_user=Depends(require_permission(Feature.ACCOUNT_SETTING.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=account_setting_service.init_permission_table_mapping_by_service(current_user, db),
        success=True,
    )


@router.get(USER_ID, response_model=CommonResponse)
def get_account_by_id(
    user_id: str,
    tenant_id: str = Query(None, alias="tenantId"),
    current_user=Depends(require_permission(Feature.ACCOUNT_SETTING.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    return account_setting_service.get_user_service_by_id(user_id, tenant_id, current_user, db)


@router.put(USER_ID, response_model=CommonResponse)
def update(
    user_id: str,
    request: UpdateAccount,
    current_user=Depends(require_permission(Feature.ACCOUNT_SETTING.name, Action.UPDATE.name)),
    db: Session = Depends(get_db),
):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=account_setting_service.update_account_by_service(user_id, request, current_user, db),
        success=True,
    )
