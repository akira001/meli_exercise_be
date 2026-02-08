from fastapi import APIRouter, Depends, Path, status
from sqlalchemy.orm import Session

from src.api.v1.cms.service.inquiry_management.schemas.inquiry_management_schema import (
    InquiryFilterParams,
    InquiryReply,
)
from src.api.v1.cms.service.inquiry_management.services import (
    inquiry_management_service,
)
from src.core.commons.response_commons import (
    CommonResponse,
    Message,
    PaginatedAnyResponse,
)
from src.core.constants.path_constants import ADMIN, CUSTOMER_CENTER, INQUIRY, V1
from src.core.constants.path_variable_constants import INQUIRY_ID
from src.core.database import get_db
from src.core.enums.enums import Action, Feature
from src.deps.deps import require_permission

router = APIRouter(prefix=ADMIN + V1 + CUSTOMER_CENTER, tags=["customer_center"])


@router.get(INQUIRY, response_model=PaginatedAnyResponse)
def get_inquiry_list(
    request: InquiryFilterParams = Depends(),
    current_user=Depends(require_permission(Feature.INQUIRY.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    return inquiry_management_service.get_inquiry_list(request, current_user, db)


@router.post(INQUIRY + INQUIRY_ID, response_model=CommonResponse)
def reply_inquiry(
    request: InquiryReply,
    inquiry_id: str = Path(alias="inquiryId"),
    current_user=Depends(require_permission(Feature.INQUIRY.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    inquiry_management_service.reply_inquiry(inquiry_id, request, current_user, db)
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=None,
        success=True,
    )
