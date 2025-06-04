from typing import List

from sqlalchemy.orm import Session
from src.api.auth.schemas.auth_schemas import CurrentUser
from src.wrs.api import workout as external_service

from src.api.v1.workout.schemas.workout_schema import WorkoutDetail
from src.api.v1.workout.schemas.routine_schema import Workout

def get_workout_by_id(workout_id : str, current_user : CurrentUser, db: Session) -> Workout:
    return external_service.get_workout_by_id(workout_id)


def get_workout(params: dict, current_user : CurrentUser, db: Session) -> List[WorkoutDetail]:
    return external_service.get_workout(params)