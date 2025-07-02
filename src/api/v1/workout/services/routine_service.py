import uuid as uuid_pkg
from datetime import datetime, timezone
from typing import List

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.api.auth.schemas.auth_schemas import CurrentUser
from src.api.v1.workout.schemas.routine_schema import FeedbackOutcome, RoutineItem
from src.api.v1.workout.schemas.workout_schema import UpdateRoutineWorkoutDuration
from src.api.v1.workout.services import format_datetime_utc, init_user_uuid
from src.core.commons.error_message_commons import MISSING_SENT_BASIC_INFO
from src.core.exception.application_exceptions import NotFoundException
from src.core.models.models import RoutineModel, WorkoutModel
from src.wrs.api import outcome as outcome_service
from src.wrs.api import routine as external_service


def get_workout_routine(current_user: CurrentUser, db: Session) -> List[RoutineItem]:
    user_uuid = init_user_uuid(current_user, db)

    if user_uuid is None:
        raise NotFoundException(MISSING_SENT_BASIC_INFO)

    routines: List[RoutineItem] = external_service.get_workout_routine(user_uuid)
    for routine in routines:
        routine.id = str(uuid_pkg.uuid4())

    return routines


def update_routine_workout_duration(request: UpdateRoutineWorkoutDuration, current_user: CurrentUser, db: Session):

    routine_model = db.execute(
        select(RoutineModel).where(
            RoutineModel.uuid == request.id,
            RoutineModel.user_id == current_user.user_id,
            RoutineModel.tenant_id == current_user.tenant.id,
        )
    ).scalar_one_or_none()

    if not routine_model:
        routine_model = RoutineModel(
            uuid=request.id,
            user_id=current_user.user_id,
            tenant_id=current_user.tenant.id,
        )
        db.add(routine_model)

    routine_model.performances = request.performances or routine_model.performances
    routine_model.body_parts = request.bodyparts or routine_model.body_parts
    routine_model.thumbnail = request.thumbnail or routine_model.thumbnail
    routine_model.duration = request.duration or routine_model.duration
    routine_model.equipments = request.equipments or routine_model.equipments

    workout_ids = [item.id for item in request.workouts]

    workout_models = (
        db.execute(
            select(WorkoutModel).where(
                WorkoutModel.user_id == current_user.user_id,
                WorkoutModel.tenant_id == current_user.tenant.id,
                WorkoutModel.routine_id == request.id,
                WorkoutModel.uuid_wrs.in_(workout_ids),
            )
        )
        .scalars()
        .all()
    )

    workout_model_map = {item.uuid_wrs: item for item in workout_models}
    new_records = []

    for item in request.workouts:
        workout_model = workout_model_map.get(item.id)
        if workout_model:
            workout_model.progress_duration = item.progress_duration
        else:
            new_records.append(
                WorkoutModel(
                    uuid_wrs=item.id,
                    user_id=current_user.user_id,
                    tenant_id=current_user.tenant.id,
                    routine_id=request.id,
                    progress_duration=item.progress_duration,
                )
            )

    if new_records:
        db.add_all(new_records)

    db.commit()


def send_feedback(request: FeedbackOutcome, current_user: CurrentUser, db: Session):
    routine_model = db.execute(
        select(RoutineModel).where(
            RoutineModel.uuid == request.routine_id,
            RoutineModel.user_id == current_user.user_id,
            RoutineModel.tenant_id == current_user.tenant.id,
        )
    ).scalar_one_or_none()

    if routine_model:
        routine_model.feedback_difficulty_level = request.difficulty_level.value
        routine_model.feedback_reason = request.reason or routine_model.feedback_reason
        db.commit()

    feedback = {
        "userUuid": current_user.user_uuid,
        "beginAt": format_datetime_utc(datetime.now(timezone.utc)),
        "detail": {"workoutDifficulty": request.difficulty_level.value},
    }
    outcome_service.send_feedback(feedback)
