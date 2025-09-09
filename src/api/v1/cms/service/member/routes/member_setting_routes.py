from fastapi import APIRouter, Depends, Query, status
from sqlalchemy.orm import Session

from src.api.v1.cms.service.member.schemas.member_setting_schema import (
    CreateMember,
    MemberDetail,
    MemberFilterParams,
    SendInvitation,
)
from src.api.v1.cms.service.member.services import member_setting_service
from src.core.commons.message_commons import CREATE_MEMBER_SUCCESSFULLY
from src.core.commons.response_commons import CommonResponse, Message, PaginatedResponse
from src.core.constants.path_constants import (
    ADMIN,
    MEMBER_SETTING,
    RESEND_INVITATION,
    TENANT_MEMBER,
    TREATMENT,
    V1,
)
from src.core.constants.path_variable_constants import USER_ID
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


@router.post(RESEND_INVITATION, response_model=CommonResponse)
def resend_invitation(
    request: SendInvitation,
    current_user=Depends(require_permission(Feature.MEMBER_SETTING.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    member_setting_service.resend_invitation(request, current_user, db),
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=None,
        success=True,
    )


@router.get(TREATMENT, response_model=CommonResponse)
def get_treatments(
    current_user=Depends(require_permission(Feature.MEMBER_SETTING.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=member_setting_service.get_treatments(current_user, db),
        success=True,
    )


@router.get(USER_ID, response_model=CommonResponse)
def get_member_by_id(
    user_id: str,
    tenant_id: str = Query(None, alias="tenantId"),
    current_user=Depends(require_permission(Feature.MEMBER_SETTING.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=member_setting_service.get_member_by_id(user_id, tenant_id, current_user, db),
        success=True,
    )


@router.put(USER_ID, response_model=CommonResponse)
def update(
    user_id: str,
    request: MemberDetail,
    current_user=Depends(require_permission(Feature.MEMBER_SETTING.name, Action.UPDATE.name)),
    db: Session = Depends(get_db),
):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=member_setting_service.update_member(user_id, request, current_user, db),
        success=True,
    )
