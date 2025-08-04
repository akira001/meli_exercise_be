from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from src.api.v1.cms.service.member.schemas.member_setting_schema import (
    CreateMember,
    MemberFilterParams,
)
from src.api.v1.cms.service.member.services import member_setting_service
from src.core.commons.message_commons import CREATE_MEMBER_SUCCESSFULLY
from src.core.commons.response_commons import CommonResponse, Message, PaginatedResponse
from src.core.constants.path_constants import ADMIN, MEMBER_SETTING, TENANT_MEMBER, V1
from src.core.database import get_db
from src.core.enums.enums import Action, Feature
from src.deps.deps import require_permission

router = APIRouter(prefix=ADMIN + V1 + MEMBER_SETTING, tags=["member_setting"])


@router.get("", response_model=PaginatedResponse)
def get_members_info(
    request: MemberFilterParams = Depends(),
    current_user=Depends(require_permission(Feature.MEMBER_SETTING.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    return member_setting_service.get_members_info(request, current_user, db)


@router.post("", response_model=CommonResponse)
def create_member(
    request: CreateMember,
    current_user=Depends(require_permission(Feature.MEMBER_SETTING.name, Action.CREATE.name)),
    db: Session = Depends(get_db),
):
    member_setting_service.create_member(request, current_user, db)
    return CommonResponse(
        message=Message(description=CREATE_MEMBER_SUCCESSFULLY, code=status.HTTP_200_OK),
        data=None,
        success=True,
    )


@router.get(TENANT_MEMBER, response_model=CommonResponse)
def get_tenant_member(
    tenant_id: str = Query(alias="tenantId"),
    current_user=Depends(require_permission(Feature.MEMBER_SETTING.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=member_setting_service.get_tenant_member(tenant_id, current_user, db),
        success=True,
    )
