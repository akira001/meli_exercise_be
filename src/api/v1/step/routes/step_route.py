from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from starlette import status

from src.api.v1.step.schemas.step_schema import StepInfo
from src.api.v1.step.services import step_service
from src.core.commons.message_commons import SEND_STEP_COUNT_SUCCESSFULLY
from src.core.commons.response_commons import CommonResponse, Message
from src.core.constants.path_constants import EXERCISE, STEP, V1
from src.core.database import get_db
from src.core.enums.enums import Action, Feature
from src.deps.deps import require_permission

router = APIRouter(prefix=EXERCISE + V1 + STEP, tags=["step"])


@router.post("", response_model=CommonResponse)
def send_step_count(
    requests: List[StepInfo],
    current_user=Depends(require_permission(Feature.STEP.name, Action.CREATE.name)),
    db: Session = Depends(get_db),
):
    step_service.send_step_count(requests, current_user, db),
    return CommonResponse(
        message=Message(description=SEND_STEP_COUNT_SUCCESSFULLY, code=status.HTTP_200_OK), data=None, success=True
    )
