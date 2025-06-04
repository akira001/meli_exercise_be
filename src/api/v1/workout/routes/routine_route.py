from fastapi import APIRouter, Depends
from starlette import status
from sqlalchemy.orm import Session
from src.core.database import get_db
from src.core.commons.response_commons import CommonResponse, Message
from src.core.constants.path_constants import ROUTINE, V1, EXERCISE
from src.deps.deps import require_permission
from src.core.enums.enums import Feature, Action
from src.api.v1.workout.services import routine_service

router = APIRouter(prefix=EXERCISE + V1 + ROUTINE, tags=["workout"])

@router.get("", response_model=CommonResponse)
def get_routine(current_user=Depends(require_permission(Feature.WORKOUT.name, Action.READ.name)), db: Session = Depends(get_db)):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=routine_service.get_workout_routine(current_user, db),
        success=True
    )
