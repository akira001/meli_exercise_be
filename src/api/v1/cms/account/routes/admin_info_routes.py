from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from src.api.v1.cms.account.services import admin_info_service
from src.core.commons.message_commons import GET_BASIC_INFO_SUCCESSFULLY
from src.core.commons.response_commons import CommonResponse, Message
from src.core.constants.path_constants import ADMIN, BASIC_INFORMATION, V1
from src.core.database import get_db
from src.core.enums.enums import Action, Feature
from src.deps.deps import require_permission

router = APIRouter(prefix=ADMIN + V1 + BASIC_INFORMATION, tags=["account"])


@router.get("", response_model=CommonResponse)
def get_admin_information(
    current_user=Depends(require_permission(Feature.BASIC_INFORMATION.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    return CommonResponse(
        message=Message(description=GET_BASIC_INFO_SUCCESSFULLY, code=status.HTTP_200_OK),
        data=admin_info_service.get_admin_information(current_user, db),
        success=True,
    )
