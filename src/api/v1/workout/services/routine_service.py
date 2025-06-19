import datetime
import uuid as uuid_pkg
from collections import defaultdict
from typing import List

from sqlalchemy import insert, select
from sqlalchemy.orm import Session

from src.api.auth.schemas.auth_schemas import CurrentUser
from src.api.v1.workout.schemas.routine_schema import RoutineItem
from src.api.v1.workout.schemas.workout_schema import UpdateWorkoutDuration
from src.api.v1.workout.services import init_user_uuid
from src.core.commons.error_message_commons import MISSING_SENT_BASIC_INFO
from src.core.exception.application_exceptions import NotFoundException
from src.core.models.models import RoutineModel, WorkoutModel
from src.wrs.api import routine as external_service


def get_workout_routine(current_user: CurrentUser, db: Session) -> List[RoutineItem]:
    user_uuid = init_user_uuid(current_user, db)

    if user_uuid is None:
        raise NotFoundException(MISSING_SENT_BASIC_INFO)

    routines: List[RoutineItem] = external_service.get_workout_routine(user_uuid)

    routine_models: List[dict] = []
    workout_models: List[dict] = []
    for data in routines:
        routine_id = str(uuid_pkg.uuid4())
        data.id = routine_id
        routine_models.append(
            {
                "uuid": routine_id,
                "user_id": user_uuid,
                "tenant_id": current_user.tenant.id,
                "performances": data.performances,
                "body_parts": data.bodyparts,
                "thumbnail": data.thumbnail,
                "duration": data.duration,
                "equipments": data.equipments,
            }
        )

        for workout in data.workouts:
            workout_models.append(
                {
                    "uuid_wrs": workout.id,
                    "user_id": user_uuid,
                    "tenant_id": current_user.tenant.id,
                    "routine_id": routine_id,
                    "progress_duration": 0,
                }
            )

            workout.medias = list(filter(lambda v: v.gender == current_user.gender, workout.medias)) if workout.medias else None

    db.execute(insert(RoutineModel), routine_models)
    db.execute(insert(WorkoutModel), workout_models)
    db.commit()

    return routines


def update_routine_workout_duration(request: List[UpdateWorkoutDuration], current_user: CurrentUser, db: Session):
    grouped = defaultdict(list)
    for row in request:
        grouped[row.routine_id].append(row)

    routine_ids = list(grouped.keys())

    routines = (
        db.execute(
            select(RoutineModel).where(
                RoutineModel.uuid.in_(routine_ids),
                RoutineModel.user_id == current_user.user_id,
                RoutineModel.tenant_id == current_user.tenant.id,
            )
        )
        .scalars()
        .all()
    )

    routine_map = {routine.uuid: routine for routine in routines}

    for routine_id, items in grouped.items():
        routine = routine_map.get(routine_id)
        if routine and routine.updated_at is None:
            routine.updated_at = datetime.datetime.now()

        workout_ids = [item.workout_id for item in items]
        duration_map = {item.workout_id: item.progress_duration for item in items}

        workout_models = (
            db.execute(
                select(WorkoutModel).where(
                    WorkoutModel.uuid_wrs.in_(workout_ids),
                    WorkoutModel.user_id == current_user.user_id,
                    WorkoutModel.tenant_id == current_user.tenant.id,
                    WorkoutModel.routine_id == routine_id,
                )
            )
            .scalars()
            .all()
        )

        for workout in workout_models:
            if workout.uuid_wrs in duration_map:
                workout.progress_duration = duration_map[workout.uuid_wrs]

    db.commit()
