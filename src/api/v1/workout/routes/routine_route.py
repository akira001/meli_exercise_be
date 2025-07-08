from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from starlette import status

from src.api.v1.workout.schemas.routine_schema import (
    FeedbackOutcome,
    UpdateRoutineWorkoutDuration,
)
from src.api.v1.workout.services import routine_service
from src.core.commons.message_commons import SEND_FEEDBACK_SUCCESSFULLY
from src.core.commons.response_commons import CommonResponse, Message
from src.core.constants.path_constants import (
    EXERCISE,
    FEEDBACK,
    MORE,
    ROUTINE,
    UPDATE_DURATION,
    V1,
)
from src.core.database import get_db
from src.core.enums.enums import Action, Feature
from src.deps.deps import require_permission

router = APIRouter(prefix=EXERCISE + V1 + ROUTINE, tags=["workout"])


@router.get("", response_model=CommonResponse)
def get_routine(
    current_user=Depends(require_permission(Feature.WORKOUT.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=routine_service.get_workout_routine(current_user, db),
        success=True,
    )


@router.put(UPDATE_DURATION, response_model=CommonResponse)
def update_routine_workout_duration(
    request: UpdateRoutineWorkoutDuration,
    current_user=Depends(require_permission(Feature.WORKOUT.name, Action.UPDATE.name)),
    db: Session = Depends(get_db),
):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=routine_service.update_routine_workout_duration(request, current_user, db),
        success=True,
    )


@router.post(FEEDBACK, response_model=CommonResponse)
def send_feedback(
    request: FeedbackOutcome,
    current_user=Depends(require_permission(Feature.WORKOUT.name, Action.UPDATE.name)),
    db: Session = Depends(get_db),
):
    routine_service.send_feedback(request, current_user, db)
    return CommonResponse(
        message=Message(description=SEND_FEEDBACK_SUCCESSFULLY, code=status.HTTP_200_OK), data=None, success=True
    )


@router.get(MORE, response_model=CommonResponse)
def get_routine_more(
    current_user=Depends(require_permission(Feature.WORKOUT.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=routine_service.get_workout_routine_more(current_user, db),
        success=True,
    )
