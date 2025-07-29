from datetime import datetime, timezone
from typing import Callable, List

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
from src.core.models.models import WorkoutModel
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
        select(WorkoutModel.uuid_wrs, func.max(WorkoutModel.updated_at).label("latest_update"))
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
                & (WorkoutModel.updated_at == latest_workouts.c.latest_update),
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
        select(WorkoutModel).where(
            WorkoutModel.uuid_wrs == request.workout_id,
            WorkoutModel.routine_id.is_(None),
            WorkoutModel.user_id == current_user.user_id,
            WorkoutModel.tenant_id == current_user.tenant.id,
            cast(WorkoutModel.created_at, Date) == today.date(),
        )
    ).scalar_one_or_none()

    today_workout_status = False
    if today_workout:
        today_workout_status = today_workout.is_done
        workout = today_workout
    else:
        workout = WorkoutModel(
            uuid_wrs=request.workout_id,
            user_id=current_user.user_id,
            tenant_id=current_user.tenant.id,
            routine_id=None,
            created_at=today,
        )
        db.add(workout)

    workout.progress_duration = request.progress_duration
    workout.is_done = request.is_done
    workout.updated_at = today

    workout_upsert_data: dict[str, Callable[[WorkoutModel, UpdateWorkoutDuration], None]] = {
        "performances": lambda model, req: setattr(model, "performances", list_to_json(req.performances)),
        "bodyparts": lambda model, req: setattr(model, "body_parts", list_to_json(req.bodyparts)),
        "equipments": lambda model, req: setattr(model, "equipments", list_to_json(req.equipments)),
        "thumbnail": lambda model, req: setattr(model, "thumbnail", req.thumbnail),
        "duration": lambda model, req: setattr(model, "duration", req.duration),
    }

    for key in request.model_fields_set & workout_upsert_data.keys():
        workout_upsert_data[key](workout, request)

    if today_workout is None and request.is_done:
        update_scores_from_workout(current_user, workout, db)
    elif today_workout is not None:
        if not today_workout_status and request.is_done:
            update_scores_from_workout(current_user, workout, db)

    db.commit()
