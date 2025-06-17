from typing import List

from sqlalchemy.orm import Session

from src.api.auth.schemas.auth_schemas import CurrentUser
from src.api.v1.workout.schemas.routine_schema import Workout
from src.api.v1.workout.schemas.workout_schema import WorkoutDetail
from src.wrs.api import workout as external_service


def get_workout_by_id(
    workout_id: str, current_user: CurrentUser, db: Session
) -> Workout:
    return external_service.get_workout_by_id(workout_id)


def get_workout(
    params: dict, current_user: CurrentUser, db: Session
) -> List[WorkoutDetail]:
    return external_service.get_workout(params)


def check_media_status(media_path: str, current_user: CurrentUser, db: Session) -> int:
    return external_service.check_media_status(media_path)
