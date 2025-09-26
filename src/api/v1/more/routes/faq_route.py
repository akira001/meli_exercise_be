from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from starlette import status

from src.api.v1.more.services import faq_service
from src.core.commons.response_commons import CommonResponse, Message
from src.core.constants.path_constants import EXERCISE, FAQ, MORE, V1
from src.core.database import get_db
from src.core.enums.enums import Action, Feature
from src.deps.deps import require_permission

router = APIRouter(prefix=EXERCISE + V1 + MORE + FAQ, tags=["more"])


@router.get("", response_model=CommonResponse)
def get_user_faqs(
    current_user=Depends(require_permission(Feature.FAQ.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=faq_service.get_user_faqs(current_user, db),
        success=True,
    )
