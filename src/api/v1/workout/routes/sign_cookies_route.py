from fastapi import APIRouter, Depends, Query
from starlette import status
from sqlalchemy.orm import Session
from src.core.database import get_db
from src.core.commons.response_commons import CommonResponse, Message
from src.core.constants.path_constants import WORKOUT, V1, SIGN_COOKIES, EXERCISE
from src.deps.deps import require_permission
from src.core.enums.enums import Feature, Action
from src.api.v1.workout.services import sign_cookies_service

router = APIRouter(prefix=EXERCISE + V1 + SIGN_COOKIES, tags=["workout"])

@router.get("", response_model=CommonResponse)
def get_sign_cookies(current_user=Depends(require_permission(Feature.WORKOUT.name, Action.READ.name))
                   , db: Session = Depends(get_db)):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=sign_cookies_service.get_sign_cookies(current_user, db),
        success=True
    )
