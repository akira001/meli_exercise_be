from fastapi import APIRouter, Depends, Query
from starlette import status
from sqlalchemy.orm import Session
from src.core.database import get_db
from src.core.commons.response_commons import CommonResponse, Message
from src.core.constants.path_constants import ROUTINE, WORKOUT, V1, EXERCISE
from src.core.constants.path_variable_constants import WORKOUT_ID
from src.deps.deps import require_permission
from src.core.enums.enums import Feature, Action
from src.api.v1.workout.services import routine_service, workout_service

router = APIRouter(prefix=EXERCISE + V1 + WORKOUT, tags=["workout"])


@router.get("", response_model=CommonResponse)
def get_workout(name: str = Query(default='')
               , workout_code: str = Query(default='', alias="workoutCode")
               , page: int = Query(default=1)
               , limit: int = Query(default=50)
               , order_by: str = Query(default='name', alias="orderBy")
               , sort: str = Query(default='desc')
                , current_user=Depends(require_permission(Feature.WORKOUT.name, Action.READ.name)), db: Session = Depends(get_db)):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=workout_service.get_workout({
            "name": name
            , "workoutCode": workout_code
            , "page": page
            , "limit": limit
            , "orderBy": order_by
            , "sort": sort
        } ,current_user, db),
        success=True
    )

@router.get(WORKOUT_ID, response_model=CommonResponse)
def get_workout_by_id(workout_id : str, current_user=Depends(require_permission(Feature.WORKOUT.name, Action.READ.name)), db: Session = Depends(get_db)):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=workout_service.get_workout_by_id(workout_id ,current_user, db),
        success=True
    )
