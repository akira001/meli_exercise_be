from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from starlette import status

from src.api.v1.outcome.schemas.outcome_schema import FeedbackOutcome, WorkoutOutcome
from src.api.v1.outcome.services import outcome_service
from src.core.commons.message_commons import (
    SEND_FEEDBACK_SUCCESSFULLY,
    SEND_WORKOUT_SUCCESSFULLY,
)
from src.core.commons.response_commons import CommonResponse, Message
from src.core.constants.path_constants import EXERCISE, FEEDBACK, OUTCOME, V1
from src.core.database import get_db
from src.core.enums.enums import Action, Feature
from src.deps.deps import require_permission

router = APIRouter(prefix=EXERCISE + V1 + OUTCOME, tags=["outcome"])


@router.post("", response_model=CommonResponse)
def send_workout_outcome(
    request: WorkoutOutcome,
    current_user=Depends(require_permission(Feature.WORKOUT.name, Action.UPDATE.name)),
    db: Session = Depends(get_db),
):
    outcome_service.send_workout_outcome(request, current_user, db)
    return CommonResponse(
        message=Message(description=SEND_WORKOUT_SUCCESSFULLY, code=status.HTTP_200_OK), data=None, success=True
    )


@router.post(FEEDBACK, response_model=CommonResponse)
def send_feedback(
    request: FeedbackOutcome,
    current_user=Depends(require_permission(Feature.WORKOUT.name, Action.UPDATE.name)),
    db: Session = Depends(get_db),
):
    outcome_service.send_feedback(request, current_user, db)
    return CommonResponse(
        message=Message(description=SEND_FEEDBACK_SUCCESSFULLY, code=status.HTTP_200_OK), data=None, success=True
    )
