import uuid
from datetime import datetime, timezone
from typing import List

from sqlalchemy import Date, cast, func, select
from sqlalchemy.orm import Session

from src.api.auth.schemas.auth_schemas import CurrentUser
from src.api.v1.workout.schemas.body_part_schema import (
    BodyPartDetail,
    BodyPartItem,
    BodyPartRegionDetail,
    BodyPartRegionItem,
    UpdateWorkoutDuration,
)
from src.api.v1.workout.services import list_to_json, update_scores_from_workout
from src.core.models.models import WorkoutActivityModel, WorkoutModel
from src.wrs.api import bodypart as external_service


def get_body_part_by_id(body_part_id: str, current_user: CurrentUser, db: Session) -> List[BodyPartDetail]:
    body_parts: List[BodyPartDetail] = external_service.get_body_part_by_id(body_part_id)
    get_progress_duration(body_parts, current_user, db)
    return body_parts


def get_body_part(params: dict, current_user: CurrentUser, db: Session) -> List[BodyPartItem]:
    body_parts: List[BodyPartItem] = external_service.get_body_part(params)
    return body_parts


def get_body_part_region(current_user: CurrentUser, db: Session) -> List[BodyPartRegionItem]:
    body_parts: List[BodyPartRegionItem] = external_service.get_body_part_region()
    return body_parts


def get_workout_by_body_part_region(region: str, current_user: CurrentUser, db: Session) -> List[BodyPartRegionDetail]:
    workout_body_part_region: List[BodyPartRegionDetail] = external_service.get_workout_by_body_part_region(region)
    get_progress_duration(workout_body_part_region, current_user, db)
    return workout_body_part_region


def get_progress_duration(body_parts, current_user, db):
    workout_ids = [item.id for item in body_parts]

    latest_workouts = (
        select(WorkoutModel.uuid_wrs, func.max(WorkoutModel.created_at).label("latest_update"))
        .where(
            WorkoutModel.uuid_wrs.in_(workout_ids),
            WorkoutModel.user_id == current_user.user_id,
            WorkoutModel.tenant_id == current_user.tenant.id,
            WorkoutModel.routine_id.is_(None),
        )
        .group_by(WorkoutModel.uuid_wrs)
        .subquery()
    )

    workout_models = (
        db.execute(
            select(WorkoutModel)
            .join(
                latest_workouts,
                (WorkoutModel.uuid_wrs == latest_workouts.c.uuid_wrs)
                & (WorkoutModel.created_at == latest_workouts.c.latest_update),
            )
            .where(
                WorkoutModel.user_id == current_user.user_id,
                WorkoutModel.tenant_id == current_user.tenant.id,
                WorkoutModel.routine_id.is_(None),
            )
        )
        .scalars()
        .all()
    )

    duration_map = {item.uuid_wrs: item.progress_duration for item in workout_models}

    for workout in body_parts:
        if workout.id in duration_map:
            workout.progress_duration = duration_map[workout.id]


def update_workout_duration(request: UpdateWorkoutDuration, current_user: CurrentUser, db: Session):
    today = datetime.now(timezone.utc)

    today_workout = db.execute(
        select(WorkoutModel.is_done)
        .where(
            WorkoutModel.uuid_wrs == request.workout_id,
            WorkoutModel.routine_id.is_(None),
            WorkoutModel.user_id == current_user.user_id,
            WorkoutModel.tenant_id == current_user.tenant.id,
            cast(WorkoutModel.created_at, Date) == today.date(),
        )
        .order_by(WorkoutModel.created_at.desc())
        .limit(1)
    ).scalar_one_or_none()

    workout = WorkoutModel(
        uuid_wrs=request.workout_id,
        user_id=current_user.user_id,
        tenant_id=current_user.tenant.id,
        routine_id=None,
        created_at=today,
        updated_at=today,
        progress_duration=request.progress_duration,
        is_done=request.is_done,
        duration=request.duration or 0,
        performances=list_to_json(request.performances) if request.performances else None,
        body_parts=list_to_json(request.bodyparts) if request.bodyparts else None,
        equipments=list_to_json(request.equipments) if request.equipments else None,
        thumbnail=request.thumbnail,
    )
    db.add(workout)

    previous_done_status = today_workout if today_workout else False
    if request.is_done and not previous_done_status:
        update_scores_from_workout(current_user, workout, db)

    update_workout_duration_activity(request, current_user, db)
    db.commit()


def update_workout_duration_activity(request: UpdateWorkoutDuration, current_user: CurrentUser, db: Session):
    current_time = datetime.now(timezone.utc)
    session_id = request.workout_session_id or None

    workout = db.execute(
        select(WorkoutActivityModel)
        .where(
            WorkoutActivityModel.uuid_wrs == request.workout_id,
            WorkoutActivityModel.workout_session_id == session_id,
            WorkoutActivityModel.user_id == current_user.user_id,
            WorkoutActivityModel.tenant_id == current_user.tenant.id,
            WorkoutActivityModel.routine_id.is_(None),
        )
        .order_by(WorkoutActivityModel.updated_at.desc())
        .limit(1)
    ).scalar_one_or_none()

    if workout:
        workout.progress_duration = request.progress_duration
        workout.is_done = request.is_done
        workout.duration = request.duration or 0
        workout.performances = list_to_json(request.performances) if request.performances else None
        workout.body_parts = list_to_json(request.bodyparts) if request.bodyparts else None
        workout.equipments = list_to_json(request.equipments) if request.equipments else None
        workout.thumbnail = request.thumbnail
        workout.updated_at = current_time
    else:
        workout = WorkoutActivityModel(
            uuid=str(uuid.uuid4()),
            uuid_wrs=request.workout_id,
            user_id=current_user.user_id,
            tenant_id=current_user.tenant.id,
            routine_id=None,
            workout_session_id=session_id,
            progress_duration=request.progress_duration,
            is_done=request.is_done,
            duration=request.duration or 0,
            performances=list_to_json(request.performances) if request.performances else None,
            body_parts=list_to_json(request.bodyparts) if request.bodyparts else None,
            equipments=list_to_json(request.equipments) if request.equipments else None,
            thumbnail=request.thumbnail,
            created_at=current_time,
            updated_at=current_time,
        )
        db.add(workout)

    db.commit()
    return workout.uuid
