from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from starlette import status

from src.api.v1.workout.schemas.workout_schema import UpdateWorkoutDuration
from src.api.v1.workout.services import routine_service
from src.core.commons.response_commons import CommonResponse, Message
from src.core.constants.path_constants import EXERCISE, ROUTINE, UPDATE_DURATION, V1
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
    request: List[UpdateWorkoutDuration],
    current_user=Depends(require_permission(Feature.WORKOUT.name, Action.UPDATE.name)),
    db: Session = Depends(get_db),
):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=routine_service.update_routine_workout_duration(request, current_user, db),
        success=True,
    )
