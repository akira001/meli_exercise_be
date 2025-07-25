import json
from datetime import datetime, timezone
from json import JSONDecodeError
from typing import Any, List, Optional

from sqlalchemy import Date, cast, select
from sqlalchemy.orm import Session

from src.api.auth.schemas.auth_schemas import CurrentUser
from src.api.v1.workout.schemas.routine_schema import BodyPartWorkoutItem
from src.core.commons.camel_case_model import CamelCaseModel
from src.core.constants.body_constants import (
    MAX_DAILY_POINTS,
    MIDDLE_SUB_REGION,
    WORKOUT_BODY_POINTS,
)
from src.core.enums.enums import BodyPartType, MiddleSubRegionBody, WorkoutAttribute
from src.core.models.models import UserBodyScore, UserModel, WorkoutModel

DATETIME_UTC_FORMAT = "%Y-%m-%dT%H:%M:%S.%f"


def init_user_uuid(current_user: CurrentUser, db: Session) -> str | None:
    user_uuid = current_user.user_uuid
    return (
        user_uuid
        if user_uuid
        else db.query(UserModel).filter(UserModel.id == current_user.user_id).first().user_id_recommendation
    )


def format_datetime_utc(dt: datetime) -> str:
    return dt.strftime(DATETIME_UTC_FORMAT)[:-3] + "Z"


def list_to_json(items: Optional[List[Any]]) -> Optional[str]:
    if items is None:
        return None

    if not items:
        return ""

    serialized = []
    for x in items:
        if isinstance(x, CamelCaseModel) and hasattr(x, "model_dump"):
            serialized.append(x.model_dump())
        else:
            serialized.append(x)

    return json.dumps(serialized, ensure_ascii=False)


def parse_json_list(raw, item_class):
    try:
        parsed = json.loads(raw)
        if not isinstance(parsed, list):
            parsed = [parsed]
    except (JSONDecodeError, TypeError):
        parsed = []
    return [item_class(**item) for item in parsed]


def parse_attributes(attributes: str):
    if not attributes:
        return [{}]
    try:
        return json.loads(attributes)
    except (json.JSONDecodeError, TypeError):
        return [{}]


def calculate_daily_reduce(last_updated_at: datetime, current_time: datetime) -> float:
    if not last_updated_at:
        return 0

    days_diff = (current_time - last_updated_at).days
    return -0.1 * days_diff


def update_scores_from_workout(current_user: CurrentUser, workout: WorkoutModel, db: Session):
    user_id = current_user.user_id
    tenant_id = current_user.tenant.id
    today = datetime.now(timezone.utc)

    if not workout.body_parts:
        return

    body_parts_list = parse_json_list(workout.body_parts, BodyPartWorkoutItem)
    valid_body_part_types = {bp.value for bp in BodyPartType}
    body_parts = {}

    for part in body_parts_list:
        part_name = getattr(part, "name", "").lower()
        if part_name in valid_body_part_types:
            body_part_type = next(filter(lambda bp: bp.value == part_name, BodyPartType), None)
            if body_part_type:
                body_parts[body_part_type] = body_parts.get(body_part_type, 0) + 1
        else:
            try:
                middle_sub_region = MiddleSubRegionBody(part_name)
                for body_part in MIDDLE_SUB_REGION[middle_sub_region.name]:
                    body_part_type = next(filter(lambda bp: bp.name == body_part, BodyPartType), None)
                    if body_part_type.value in valid_body_part_types:
                        body_parts[body_part_type] = body_parts.get(body_part_type, 0) + 1
            except ValueError:
                continue

    if not body_parts:
        return

    enum_type_names = [bp.name for bp in body_parts]
    existing_scores = (
        db.execute(
            select(UserBodyScore).where(
                UserBodyScore.user_id == user_id,
                UserBodyScore.tenant_id == tenant_id,
                UserBodyScore.type.in_(enum_type_names),
                cast(UserBodyScore.start_date, Date) == today.date(),
            )
        )
        .scalars()
        .all()
    )
    existing_score_map = {score.type: score for score in existing_scores}

    attribute_counts = {}
    for attr in parse_json_list(workout.performances, BodyPartWorkoutItem):
        attr_name = getattr(attr, "name", None)
        if attr_name:
            try:
                attr_enum = WorkoutAttribute(attr_name).name
                attribute_counts[attr_enum] = attribute_counts.get(attr_enum, 0) + 1
            except ValueError:
                continue

    for body_part_type in body_parts:
        enum_type_name = body_part_type.name
        existing_score = existing_score_map.get(enum_type_name)

        if existing_score:
            if existing_score.score < MAX_DAILY_POINTS:
                existing_score.score = min(MAX_DAILY_POINTS, existing_score.score + WORKOUT_BODY_POINTS)

            current_attrs = parse_attributes(str(existing_score.attributes))
            attrs_dict = current_attrs[0] if isinstance(current_attrs, list) and current_attrs else {}
            for attr, count in attribute_counts.items():
                attrs_dict[attr] = attrs_dict.get(attr, 0) + count

            existing_score.attributes = list_to_json([attrs_dict])
            existing_score.updated_at = today
        else:
            db.add(
                UserBodyScore(
                    user_id=user_id,
                    tenant_id=tenant_id,
                    type=enum_type_name,
                    score=WORKOUT_BODY_POINTS,
                    start_date=today.date(),
                    attributes=list_to_json([attribute_counts]),
                    created_at=today,
                    updated_at=today,
                )
            )

    db.commit()
