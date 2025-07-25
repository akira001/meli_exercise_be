import uuid as uuid_pkg
from datetime import datetime, timezone
from typing import List

from sqlalchemy import Date, cast, select
from sqlalchemy.orm import Session

from src.api.auth.schemas.auth_schemas import CurrentUser
from src.api.v1.workout.schemas.routine_schema import (
    FeedbackOutcome,
    RoutineItem,
    UpdateRoutineWorkoutDuration,
)
from src.api.v1.workout.services import (
    format_datetime_utc,
    init_user_uuid,
    list_to_json,
    update_scores_from_workout,
)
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
    today = datetime.now(timezone.utc)

    existing_routine = db.execute(
        select(RoutineModel).where(
            RoutineModel.uuid == request.id,
            RoutineModel.user_id == current_user.user_id,
            RoutineModel.tenant_id == current_user.tenant.id,
        )
    ).scalar_one_or_none()

    today_routine = None
    if existing_routine:
        # Check if today's routine already exists
        today_routine = db.execute(
            select(RoutineModel).where(
                RoutineModel.uuid == request.id,
                RoutineModel.user_id == current_user.user_id,
                RoutineModel.tenant_id == current_user.tenant.id,
                cast(RoutineModel.created_at, Date) == today.date(),
            )
        ).scalar_one_or_none()

    if existing_routine and not today_routine:
        # Create a new routine for today based on existing routine
        new_uuid = str(uuid_pkg.uuid4())
        routine_model = RoutineModel(
            uuid=new_uuid,
            user_id=current_user.user_id,
            tenant_id=current_user.tenant.id,
            routine_ref_uuid=request.id,
            created_at=today,
        )
        routine_id = new_uuid
        db.add(routine_model)

    elif not existing_routine:
        # Create a new routine for today
        routine_model = RoutineModel(
            uuid=request.id,
            user_id=current_user.user_id,
            tenant_id=current_user.tenant.id,
            created_at=today,
        )
        routine_id = request.id
        db.add(routine_model)

    else:
        # Today's routine already exists
        routine_model = today_routine
        routine_id = request.id
        routine_model.updated_at = today

    routine_upsert_data = {
        "performances": lambda model, req: setattr(model, "performances", req.performances),
        "bodyparts": lambda model, req: setattr(model, "body_parts", req.bodyparts),
        "equipments": lambda model, req: setattr(model, "equipments", req.equipments),
        "thumbnail": lambda model, req: setattr(model, "thumbnail", req.thumbnail),
        "duration": lambda model, req: setattr(model, "duration", req.duration),
    }

    for key in request.model_fields_set & routine_upsert_data.keys():
        routine_upsert_data[key](routine_model, request)

    workout_ids = [item.id for item in request.workouts]
    workout_models = (
        db.execute(
            select(WorkoutModel).where(
                WorkoutModel.user_id == current_user.user_id,
                WorkoutModel.tenant_id == current_user.tenant.id,
                WorkoutModel.routine_id == routine_id,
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
        prev_is_done = False

        if workout_model:
            prev_is_done = workout_model.is_done
            workout_model.progress_duration = item.progress_duration
            workout_model.is_done = item.is_done
            workout_model.updated_at = today

            workout_upsert_data = {
                "performances": lambda model, req: setattr(model, "performances", list_to_json(req.performances)),
                "bodyparts": lambda model, req: setattr(model, "body_parts", list_to_json(req.bodyparts)),
                "equipments": lambda model, req: setattr(model, "equipments", list_to_json(req.equipments)),
            }
            for key in item.model_fields_set & workout_upsert_data.keys():
                workout_upsert_data[key](workout_model, item)
        else:
            prev_is_done = False
            workout_model = WorkoutModel(
                uuid_wrs=item.id,
                user_id=current_user.user_id,
                tenant_id=current_user.tenant.id,
                routine_id=routine_id,
                progress_duration=item.progress_duration,
                performances=list_to_json(item.performances),
                body_parts=list_to_json(item.bodyparts),
                equipments=list_to_json(item.equipments),
                is_done=item.is_done,
                created_at=today,
                updated_at=today,
            )
            new_records.append(workout_model)

        if not prev_is_done and item.is_done:
            update_scores_from_workout(current_user, workout_model, db)

    if new_records:
        db.add_all(new_records)

    db.commit()


def send_feedback(request: FeedbackOutcome, current_user: CurrentUser, db: Session):
    today = datetime.now(timezone.utc)

    routine_model = db.execute(
        select(RoutineModel).where(
            RoutineModel.routine_ref_uuid == request.routine_id,
            RoutineModel.user_id == current_user.user_id,
            RoutineModel.tenant_id == current_user.tenant.id,
            cast(RoutineModel.created_at, Date) == today.date(),
        )
    ).scalar_one_or_none()

    if not routine_model:
        routine_model = db.execute(
            select(RoutineModel).where(
                RoutineModel.uuid == request.routine_id,
                RoutineModel.user_id == current_user.user_id,
                RoutineModel.tenant_id == current_user.tenant.id,
                cast(RoutineModel.created_at, Date) == today.date(),
            )
        ).scalar_one_or_none()

    if routine_model:
        routine_model.feedback_difficulty_level = request.difficulty_level.value
        routine_model.feedback_reason = request.reason or routine_model.feedback_reason
        routine_model.updated_at = today
        db.commit()

    feedback = {
        "userUuid": current_user.user_uuid,
        "beginAt": format_datetime_utc(datetime.now(timezone.utc)),
        "detail": {"workoutDifficulty": request.difficulty_level.value},
    }
    outcome_service.send_feedback(feedback)


def get_workout_routine_more(current_user: CurrentUser, db: Session) -> RoutineItem:
    user_uuid = init_user_uuid(current_user, db)

    if user_uuid is None:
        raise NotFoundException(MISSING_SENT_BASIC_INFO)

    routine: RoutineItem = external_service.get_workout_routine_more(user_uuid)
    routine.id = str(uuid_pkg.uuid4())

    return routine
