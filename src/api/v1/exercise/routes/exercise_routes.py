from fastapi import APIRouter, Depends, Request
from sqlalchemy.orm import Session
from starlette import status

from src.api.v1.exercise.schemas.exercise_schemas import (
    BasicInformation,
    BasicInformationUpdate,
)
from src.api.v1.exercise.services import exercise_services
from src.core.commons.message_commons import (
    BASIC_INFO_SUCCESSFULLY,
    GET_BASIC_INFO_SUCCESSFULLY,
    UPDATE_BASIC_INFO_SUCCESSFULLY,
)
from src.core.commons.response_commons import CommonResponse, Message
from src.core.constants.path_constants import BASIC_INFORMATION, EXERCISE, V1
from src.core.database import get_db
from src.core.enums.enums import Action, Feature
from src.deps.deps import require_permission

router = APIRouter(prefix=EXERCISE + V1, tags=["exercise"])


@router.post(BASIC_INFORMATION, response_model=CommonResponse)
def save_basic_information(
    basic_info_request: BasicInformation,
    request: Request,
    current_user=Depends(require_permission(Feature.BASIC_INFORMATION.name, Action.CREATE.name)),
    db: Session = Depends(get_db),
):
    exercise_services.save_basic_information(basic_info_request, request.state.api_key, current_user, db)
    return CommonResponse(message=Message(description=BASIC_INFO_SUCCESSFULLY, code=status.HTTP_200_OK), data=None, success=True)


@router.put(BASIC_INFORMATION, response_model=CommonResponse)
def update_basic_information(
    basic_info_request: BasicInformationUpdate,
    request: Request,
    current_user=Depends(require_permission(Feature.BASIC_INFORMATION.name, Action.UPDATE.name)),
    db: Session = Depends(get_db),
):
    exercise_services.update_basic_information(basic_info_request, request.state.api_key, current_user, db)
    return CommonResponse(
        message=Message(description=UPDATE_BASIC_INFO_SUCCESSFULLY, code=status.HTTP_200_OK), data=None, success=True
    )


@router.get(BASIC_INFORMATION, response_model=CommonResponse)
def get_basic_information(
    request: Request,
    current_user=Depends(require_permission(Feature.BASIC_INFORMATION.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    return CommonResponse(
        message=Message(description=GET_BASIC_INFO_SUCCESSFULLY, code=status.HTTP_200_OK),
        data=exercise_services.get_basic_information(request.state.api_key, current_user, db),
        success=True,
    )
