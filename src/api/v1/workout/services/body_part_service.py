from typing import List

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.api.auth.schemas.auth_schemas import CurrentUser
from src.api.v1.workout.schemas.body_part_schema import (
    BodyPartDetail,
    BodyPartItem,
    BodyPartRegionDetail,
    BodyPartRegionItem,
    UpdateWorkoutDuration,
)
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


def update_workout_duration(request: UpdateWorkoutDuration, current_user: CurrentUser, db: Session):
    values = {
        "tenant_id": current_user.tenant.id,
        "user_id": current_user.user_id,
        "uuid_wrs": request.workout_id,
        "routine_id": None,
        "progress_duration": request.progress_duration,
    }

    record = db.execute(
        select(WorkoutModel).where(
            WorkoutModel.uuid_wrs == values["uuid_wrs"],
            WorkoutModel.routine_id == values["routine_id"],
            WorkoutModel.user_id == values["user_id"],
            WorkoutModel.tenant_id == values["tenant_id"],
        )
    ).scalar_one_or_none()

    if record:
        record.progress_duration = values["progress_duration"]
    else:
        workout = WorkoutModel(**values)
        db.add(workout)
    db.commit()


def get_progress_duration(body_parts, current_user, db):
    workout_ids = [item.id for item in body_parts]
    workout_models = (
        db.execute(
            select(WorkoutModel).where(
                WorkoutModel.uuid_wrs.in_(workout_ids),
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
