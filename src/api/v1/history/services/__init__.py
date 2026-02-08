import json
from datetime import datetime, timezone
from json import JSONDecodeError

from sqlalchemy.orm import Session

from src.api.auth.schemas.auth_schemas import CurrentUser
from src.core.models.models import RoutineModel, UserModel, WorkoutModel

ROUTINE_FIELDS = [
    (RoutineModel.uuid, "routine_uuid"),
    (RoutineModel.user_id, "user_id"),
    (RoutineModel.tenant_id, "tenant_id"),
    (RoutineModel.updated_at, "routine_updated_at"),
    (RoutineModel.thumbnail, "routine_thumbnail"),
    (RoutineModel.duration, "routine_duration"),
    (RoutineModel.body_parts, "routine_body_parts"),
    (RoutineModel.equipments, "routine_equipments"),
    (RoutineModel.performances, "routine_performances"),
    (RoutineModel.created_at, "routine_created_at"),
    (RoutineModel.division_type, "routine_division_type"),
    (RoutineModel.uuid_wrs, "routine_uuid_wrs"),
]

WORKOUT_FIELDS = [
    (WorkoutModel.uuid_wrs, "workout_uuid_wrs"),
    (WorkoutModel.progress_duration, "progress_duration"),
    (WorkoutModel.created_at, "workout_created_at"),
    (WorkoutModel.duration, "workout_duration"),
    (WorkoutModel.thumbnail, "workout_thumbnail"),
    (WorkoutModel.equipments, "workout_equipments"),
    (WorkoutModel.body_parts, "workout_body_parts"),
    (WorkoutModel.performances, "workout_performances"),
    (WorkoutModel.is_done, "workout_is_done"),
    (WorkoutModel.body_part_region, "workout_body_part_region"),
]

routine_field_map = {model_field: label for model_field, label in ROUTINE_FIELDS}
workout_field_map = {model_field: label for model_field, label in WORKOUT_FIELDS}


def init_user_uuid(current_user: CurrentUser, db: Session) -> str | None:
    user_uuid = current_user.user_uuid
    return (
        user_uuid
        if user_uuid
        else db.query(UserModel).filter(UserModel.id == current_user.user_id).first().user_id_recommendation
    )


def map_row_to_dict(row, fields):
    return {label: getattr(row, label, None) for _, label in fields}


def parse_json_list(raw, item_class):
    try:
        parsed = json.loads(raw)
        if not isinstance(parsed, list):
            parsed = [parsed]
    except (JSONDecodeError, TypeError):
        parsed = []
    return [item_class(**item) for item in parsed if item.get("id") is not None and item.get("name") is not None]


def to_datetime_utc(dt: datetime):
    dt = dt.replace(tzinfo=timezone.utc)
    return dt.isoformat().replace("+00:00", "Z")
