from typing import List, Sequence

from fastapi import APIRouter, Depends, Request, status
from sqlalchemy import select
from sqlalchemy.orm import Session

from src.api.v1.cms.schemas.account_setting_schema import FilterParams, AccountInfo, UpdateAccount
from src.api.v1.cms.services import account_setting_service
from src.core.commons.response_commons import CommonResponse, Message, PaginatedResponse
from src.core.constants.path_constants import ADMIN, ACCOUNT_SETTING, V1, PERMISSION_MAPPING
from src.core.database import get_db
from src.core.enums.enums import Feature, Action, Role
from src.core.middleware import ROOT
from src.core.models.models import TenantModel
from src.deps.deps import require_permission

router = APIRouter(prefix=ADMIN + V1 + ACCOUNT_SETTING, tags=["workout"])

@router.get("", response_model=PaginatedResponse)
def get_accounts(
    request: FilterParams = Depends(),
    current_user=Depends(require_permission(Feature.ACCOUNT_SETTING.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    return account_setting_service.get_accounts_by_agency(request, current_user, db)


@router.get(PERMISSION_MAPPING, response_model=CommonResponse)
def get_permission_mapping(
    current_user=Depends(require_permission(Feature.ACCOUNT_SETTING.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=account_setting_service.get_permission_mapping_by_agency(current_user, db),
        success=True,
    )

@router.put("", response_model=CommonResponse)
def update(
    request: UpdateAccount,
    current_user=Depends(require_permission(Feature.ACCOUNT_SETTING.name, Action.UPDATE.name)),
    db: Session = Depends(get_db),
):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=account_setting_service.update_account_by_agency(request, current_user, db),
        success=True,
    )