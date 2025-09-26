from fastapi import APIRouter, Depends, Path, status
from sqlalchemy.orm import Session

from src.api.v1.cms.service.faq_management.schemas.faq_management_schema import (
    CreateFaqItem,
    FaqFilterParams,
    UpdateFaqPositions,
    UpdateStatusFaq,
)
from src.api.v1.cms.service.faq_management.services import faq_management_service
from src.core.commons.response_commons import (
    CommonResponse,
    Message,
    PaginatedAnyResponse,
)
from src.core.constants.path_constants import (
    ADMIN,
    CUSTOMER_CENTER,
    FAQ,
    POSITION,
    STATUS,
    V1,
)
from src.core.constants.path_variable_constants import FAQ_ID
from src.core.database import get_db
from src.core.enums.enums import Action, Feature
from src.deps.deps import require_permission

router = APIRouter(prefix=ADMIN + V1 + CUSTOMER_CENTER + FAQ, tags=["customer_center"])


@router.get("", response_model=PaginatedAnyResponse)
def get_faqs(
    request: FaqFilterParams = Depends(),
    current_user=Depends(require_permission(Feature.FAQ.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    return faq_management_service.get_faqs(request, current_user, db)


@router.post("", response_model=CommonResponse)
def create_faq(
    request: CreateFaqItem,
    current_user=Depends(require_permission(Feature.FAQ.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    faq_management_service.create_faq(request, current_user, db)
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=None,
        success=True,
    )


@router.put(POSITION, response_model=CommonResponse)
def update_faq_positions(
    request: UpdateFaqPositions,
    current_user=Depends(require_permission(Feature.FAQ.name, Action.UPDATE.name)),
    db: Session = Depends(get_db),
):
    faq_management_service.update_faq_positions(request, current_user, db)
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=None,
        success=True,
    )


@router.put(FAQ_ID + STATUS, response_model=CommonResponse)
def update_status(
    request: UpdateStatusFaq,
    faq_id: str = Path(alias="faqId"),
    current_user=Depends(require_permission(Feature.FAQ.name, Action.UPDATE.name)),
    db: Session = Depends(get_db),
):
    faq_management_service.update_status(faq_id, request, current_user, db)
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=None,
        success=True,
    )


@router.put(FAQ_ID, response_model=CommonResponse)
def update_faq(
    request: CreateFaqItem,
    faq_id: str = Path(alias="faqId"),
    current_user=Depends(require_permission(Feature.FAQ.name, Action.UPDATE.name)),
    db: Session = Depends(get_db),
):
    faq_management_service.update_faq(faq_id, request, current_user, db)
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=None,
        success=True,
    )
