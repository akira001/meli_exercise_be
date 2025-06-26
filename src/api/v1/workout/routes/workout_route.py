from fastapi import APIRouter, Depends, Path, Query, Response
from sqlalchemy.orm import Session
from starlette import status

from src.api.v1.workout.schemas.workout_schema import WorkoutOutcome
from src.api.v1.workout.services import workout_service
from src.core.commons.message_commons import SEND_WORKOUT_SUCCESSFULLY
from src.core.commons.response_commons import CommonResponse, Message
from src.core.constants.path_constants import EXERCISE, MEDIA, OUTCOME, V1, WORKOUT
from src.core.constants.path_variable_constants import MEDIA_PATH, WORKOUT_ID
from src.core.database import get_db
from src.core.enums.enums import Action, Feature
from src.deps.deps import require_permission

router = APIRouter(prefix=EXERCISE + V1 + WORKOUT, tags=["workout"])


@router.get("", response_model=CommonResponse)
def get_workout(
    name: str = Query(default=""),
    workout_code: str = Query(default="", alias="workoutCode"),
    page: int = Query(default=1),
    limit: int = Query(default=50),
    order_by: str = Query(default="name", alias="orderBy"),
    sort: str = Query(default="desc"),
    current_user=Depends(require_permission(Feature.WORKOUT.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=workout_service.get_workout(
            {
                "name": name,
                "workoutCode": workout_code,
                "page": page,
                "limit": limit,
                "orderBy": order_by,
                "sort": sort,
            },
            current_user,
            db,
        ),
        success=True,
    )


@router.get(MEDIA + MEDIA_PATH, response_model=CommonResponse)
def check_media_status(
    response: Response,
    media_path: str = Path(alias="mediaPath"),
    current_user=Depends(require_permission(Feature.WORKOUT.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    status_code: int = workout_service.check_media_status(media_path, current_user, db)
    response.status_code = status_code

    return CommonResponse(
        message=Message(code=status_code),
        data=None,
        success=True,
    )


@router.post(OUTCOME, response_model=CommonResponse)
def send_workout_outcome(
    request: WorkoutOutcome,
    current_user=Depends(require_permission(Feature.WORKOUT.name, Action.UPDATE.name)),
    db: Session = Depends(get_db),
):
    workout_service.send_workout_outcome(request, current_user, db)
    return CommonResponse(
        message=Message(description=SEND_WORKOUT_SUCCESSFULLY, code=status.HTTP_200_OK), data=None, success=True
    )


@router.get(WORKOUT_ID, response_model=CommonResponse)
def get_workout_by_id(
    workout_id: str = Path(alias="workoutId"),
    current_user=Depends(require_permission(Feature.WORKOUT.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=workout_service.get_workout_by_id(workout_id, current_user, db),
        success=True,
    )
