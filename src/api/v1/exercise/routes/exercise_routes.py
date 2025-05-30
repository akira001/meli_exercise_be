from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session
from starlette import status

from src.api.v1.exercise.schemas.exercise_schemas import BasicInformation
from src.core.commons.response_commons import CommonResponse, Message
from src.core.constants.message_constants import BASIC_INFO_SUCCESSFULLY
from src.core.constants.path_constants import EXERCISE, BASIC_INFORMATION, V1
from src.core.database import get_db
from src.deps.deps import require_permission
from src.core.enums.enums import Feature, Action
from src.api.v1.exercise.services import exercise_services

router = APIRouter(prefix=EXERCISE + V1, tags=["exercise"])


@router.post(BASIC_INFORMATION, response_model=CommonResponse)
def save_basic_information(basic_info_request: BasicInformation, request: Request,
                           current_user=Depends(require_permission(Feature.BASIC_INFORMATION.name, Action.CREATE.name)),
                           db: Session = Depends(get_db)):
    exercise_services.save_basic_information(basic_info_request, request.state.api_key, current_user, db)
    return CommonResponse(
        message=Message(description=BASIC_INFO_SUCCESSFULLY, code=status.HTTP_200_OK),
        data=None,
        success=True
    )
