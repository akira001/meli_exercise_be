import uuid as uuid_pkg
from copy import deepcopy
from datetime import datetime, timezone
from typing import List

from sqlalchemy import Date, cast, select
from sqlalchemy.orm import Session

from src.api.auth.schemas.auth_schemas import CurrentUser
from src.api.v1.workout.schemas.routine_schema import (
    FeedbackOutcome,
    RoutineItem,
    RoutineItemWrs,
    UpdateRoutineWorkoutDuration,
)
from src.api.v1.workout.services import (
    format_datetime_utc,
    init_user_uuid,
    list_to_json,
    update_scores_from_workout_routine,
)
from src.core.commons.error_message_commons import MISSING_SENT_BASIC_INFO
from src.core.enums.enums import ExerciseDivisionType
from src.core.exception.application_exceptions import NotFoundException
from src.core.models.models import (
    RoutineActivityModel,
    RoutineModel,
    WorkoutActivityModel,
    WorkoutModel,
)
from src.wrs.api import outcome as outcome_service
from src.wrs.api import routine as external_service


def get_workout_routine(current_user: CurrentUser, db: Session) -> List[RoutineItemWrs]:
    user_uuid = init_user_uuid(current_user, db)

    if user_uuid is None:
        raise NotFoundException(MISSING_SENT_BASIC_INFO)

    routine_items = []

    routine_wrs: List[RoutineItemWrs] = external_service.get_workout_routine(user_uuid)
    for item in routine_wrs:
        performances_list = []
        if item.performances:
            performances_list = [perf.name for perf in item.performances if perf.name]

        body_parts_list = []
        if item.bodyparts:
            body_parts_list = [bodypart.name for bodypart in item.bodyparts if bodypart.name]

        routine_item = RoutineItem(
            id=str(uuid_pkg.uuid4()),
            id_wrs=item.id,
            name=item.name,
            performances=performances_list,
            bodyparts=body_parts_list,
            thumbnail=item.thumbnail,
            duration=item.duration,
            equipments=item.equipments,
            workouts=item.workouts,
            division_type=ExerciseDivisionType.RECOMMENDATION.name,
            routine_type=item.routineType,
            primary_bodypart=item.primaryBodypart,
            primary_performance=item.primaryPerformance,
        )
        routine_items.append(routine_item)

    return routine_items


def update_routine_workout_duration(request: UpdateRoutineWorkoutDuration, current_user: CurrentUser, db: Session):
    existing_routine = db.execute(
        select(RoutineModel).where(
            RoutineModel.uuid == request.id,
            RoutineModel.user_id == current_user.user_id,
            RoutineModel.tenant_id == current_user.tenant.id,
        )
    ).scalar_one_or_none()

    current_time = datetime.now(timezone.utc)

    routine_id = request.id if not existing_routine else str(uuid_pkg.uuid4())

    routine_model = RoutineModel(
        uuid=routine_id,
        uuid_wrs=request.id_wrs,
        user_id=current_user.user_id,
        tenant_id=current_user.tenant.id,
        routine_ref_uuid=request.id if existing_routine else None,
        performances=request.performances,
        body_parts=request.bodyparts,
        equipments=request.equipments,
        thumbnail=request.thumbnail,
        duration=request.duration,
        division_type=request.division_type,
        created_at=current_time,
        updated_at=current_time,
    )
    db.add(routine_model)

    new_workouts = []
    for item in request.workouts:
        workout_current_time = datetime.now(timezone.utc)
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
            created_at=workout_current_time,
            updated_at=workout_current_time,
        )
        new_workouts.append(workout_model)

    if new_workouts:
        db.add_all(new_workouts)

    update_routine_workout_duration_activity(request, current_user, db)

    db.commit()


def send_feedback(request: FeedbackOutcome, current_user: CurrentUser, db: Session):
    today = datetime.now(timezone.utc)

    routine_model = db.execute(
        select(RoutineModel)
        .where(
            RoutineModel.routine_ref_uuid == request.routine_id,
            RoutineModel.user_id == current_user.user_id,
            RoutineModel.tenant_id == current_user.tenant.id,
            cast(RoutineModel.created_at, Date) == today.date(),
        )
        .order_by(RoutineModel.created_at.desc())
        .limit(1)
    ).scalar_one_or_none()

    if not routine_model:
        routine_model = db.execute(
            select(RoutineModel)
            .where(
                RoutineModel.uuid == request.routine_id,
                RoutineModel.user_id == current_user.user_id,
                RoutineModel.tenant_id == current_user.tenant.id,
                cast(RoutineModel.created_at, Date) == today.date(),
            )
            .order_by(RoutineModel.created_at.desc())
        ).scalar_one_or_none()

    if routine_model:
        routine_model.feedback_difficulty_level = request.difficulty_level.value
        routine_model.feedback_reason = request.reason or None
        db.commit()

    send_feedback_activity(request, current_user, db)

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

    routine_wrs: RoutineItemWrs = external_service.get_workout_routine_more(user_uuid)

    performances_list = []
    if routine_wrs.performances:
        performances_list = [perf.name for perf in routine_wrs.performances if perf.name]

    body_parts_list = []
    if routine_wrs.bodyparts:
        body_parts_list = [bodypart.name for bodypart in routine_wrs.bodyparts if bodypart.name]

    routine_item = RoutineItem(
        id=str(uuid_pkg.uuid4()),
        id_wrs=routine_wrs.id,
        name=routine_wrs.name,
        performances=performances_list,
        bodyparts=body_parts_list,
        thumbnail=routine_wrs.thumbnail,
        duration=routine_wrs.duration,
        equipments=routine_wrs.equipments,
        workouts=routine_wrs.workouts,
        division_type=ExerciseDivisionType.FILL.name,
        routine_type=routine_wrs.routineType,
        primary_bodypart=routine_wrs.primaryBodypart,
        primary_performance=routine_wrs.primaryPerformance,
    )

    return routine_item


def update_routine_workout_duration_activity(request: UpdateRoutineWorkoutDuration, current_user: CurrentUser, db: Session):
    current_time = datetime.now(timezone.utc)
    session_id = request.workout_session_id or None

    recent_activity = None
    if session_id:
        recent_activity = db.execute(
            select(RoutineActivityModel)
            .where(
                RoutineActivityModel.user_id == current_user.user_id,
                RoutineActivityModel.tenant_id == current_user.tenant.id,
                RoutineActivityModel.routine_ref_uuid == request.id,
                RoutineActivityModel.workout_session_id == session_id,
            )
            .order_by(RoutineActivityModel.updated_at.desc())
            .limit(1)
        ).scalar_one_or_none()

    if recent_activity:
        activity_id = recent_activity.uuid
        recent_activity.uuid_wrs = request.id_wrs
        recent_activity.duration = request.duration
        recent_activity.updated_at = current_time

        existing_workout_activities = (
            db.execute(
                select(WorkoutActivityModel).where(
                    WorkoutActivityModel.user_id == current_user.user_id,
                    WorkoutActivityModel.tenant_id == current_user.tenant.id,
                    WorkoutActivityModel.routine_id == activity_id,
                )
            )
            .scalars()
            .all()
        )
        existing_workout_activities_old = deepcopy(existing_workout_activities)
        workout_map = {wa.uuid_wrs: wa for wa in existing_workout_activities}

        workout_activities = []
        for item in request.workouts:

            if item.id in workout_map:
                workout = workout_map[item.id]
                workout.progress_duration = item.progress_duration
                workout.performances = list_to_json(item.performances)
                workout.body_parts = list_to_json(item.bodyparts)
                workout.equipments = list_to_json(item.equipments)
                workout.is_done = item.is_done
            else:

                workout_activity = WorkoutActivityModel(
                    uuid=str(uuid_pkg.uuid4()),
                    uuid_wrs=item.id,
                    user_id=current_user.user_id,
                    tenant_id=current_user.tenant.id,
                    routine_id=activity_id,
                    progress_duration=item.progress_duration,
                    performances=list_to_json(item.performances),
                    body_parts=list_to_json(item.bodyparts),
                    equipments=list_to_json(item.equipments),
                    is_done=item.is_done,
                    workout_session_id=session_id,
                )
                workout_activities.append(workout_activity)

        update_scores_from_workout_routine(current_user, request, recent_activity, existing_workout_activities_old, db)
        db.add_all(workout_activities)

    else:
        activity_id = str(uuid_pkg.uuid4())
        routine_activity = RoutineActivityModel(
            uuid=activity_id,
            uuid_wrs=request.id_wrs,
            user_id=current_user.user_id,
            tenant_id=current_user.tenant.id,
            routine_ref_uuid=request.id,
            workout_session_id=session_id,
            thumbnail=request.thumbnail,
            duration=request.duration,
            body_parts=request.bodyparts,
            equipments=request.equipments,
            performances=request.performances,
            division_type=request.division_type,
            created_at=current_time,
            updated_at=current_time,
        )

        workout_activities = []
        for item in request.workouts:
            workout_activity = WorkoutActivityModel(
                uuid=str(uuid_pkg.uuid4()),
                uuid_wrs=item.id,
                user_id=current_user.user_id,
                tenant_id=current_user.tenant.id,
                routine_id=activity_id,
                progress_duration=item.progress_duration,
                performances=list_to_json(item.performances),
                body_parts=list_to_json(item.bodyparts),
                equipments=list_to_json(item.equipments),
                is_done=item.is_done,
                workout_session_id=session_id,
            )
            workout_activities.append(workout_activity)

        update_scores_from_workout_routine(current_user, request, routine_activity, [], db)
        db.add(routine_activity)
        db.add_all(workout_activities)

    db.commit()


def send_feedback_activity(request: FeedbackOutcome, current_user: CurrentUser, db: Session):
    routine_activity = db.execute(
        select(RoutineActivityModel)
        .where(
            RoutineActivityModel.routine_ref_uuid == request.routine_id,
            RoutineActivityModel.user_id == current_user.user_id,
            RoutineActivityModel.tenant_id == current_user.tenant.id,
        )
        .order_by(RoutineActivityModel.updated_at.desc())
        .limit(1)
    ).scalar_one_or_none()

    if routine_activity:
        routine_activity.feedback_difficulty_level = request.difficulty_level.value
        routine_activity.feedback_reason = request.reason or None
        db.commit()
