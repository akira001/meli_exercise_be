from typing import List
import uuid as uuid_pkg

from fastapi import HTTPException
from sqlalchemy.orm import Session
from src.api.auth.schemas.auth_schemas import CurrentUser
from src.wrs.api import routine as external_service
from src.core.commons.error_message_commons import MISSING_SENT_BASIC_INFO

from src.api.v1.workout.schemas.routine_schema import RoutineItem
from src.api.v1.workout.services import init_user_uuid

def get_workout_routine(current_user : CurrentUser, db: Session) -> List[RoutineItem]:
    user_uuid = init_user_uuid(current_user, db)

    if user_uuid is None:
        raise HTTPException(status_code=404, detail=MISSING_SENT_BASIC_INFO)

    routines : List[RoutineItem] = external_service.get_workout_routine(user_uuid)

    for data in routines:
        routine_id = str(uuid_pkg.uuid4())
        data.id = routine_id

    return routines
