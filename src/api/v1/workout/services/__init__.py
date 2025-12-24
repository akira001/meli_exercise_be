import json
from collections import deque
from datetime import datetime, timezone
from json import JSONDecodeError
from typing import Any, List, Optional, Set

from sqlalchemy import Date, cast, select
from sqlalchemy.orm import Session

from src.api.auth.schemas.auth_schemas import CurrentUser
from src.api.v1.workout.schemas.body_part_schema import UpdateWorkoutDuration
from src.api.v1.workout.schemas.routine_schema import UpdateRoutineWorkoutDuration
from src.core.commons.camel_case_model import CamelCaseModel
from src.core.constants.data_constants import (
    MAX_DAILY_WORKOUT_SCORE,
    SCORE_PER_WORKOUT_BODY_PART,
    SCORE_PER_WORKOUT_ROUTINE,
)
from src.core.constants.exercise_area_constants import (
    get_all_child,
    get_children,
    get_code_from_name,
)
from src.core.enums.enums import BodyPartType, WorkoutAttribute
from src.core.models.models import (
    RoutineActivityModel,
    UserBodyScore,
    UserModel,
    WorkoutActivityModel,
)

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


def update_scores_from_workout(current_user: CurrentUser, request: UpdateWorkoutDuration, db: Session):
    user_id = current_user.user_id
    tenant_id = current_user.tenant.id
    today = datetime.now(timezone.utc)

    if not request.bodyparts:
        return

    body_parts_score = {}

    for part_request in request.bodyparts:
        part_name = getattr(part_request, "name", "").lower()

        code_body = get_code_from_name(part_name)
        children = get_children(code_body)

        if children:
            for item in children:
                leaf_nodes = get_all_child(item)
                for child in leaf_nodes:
                    body_part_enum = BodyPartType[child]
                    body_parts_score[body_part_enum] = body_parts_score.get(body_part_enum, 0) + SCORE_PER_WORKOUT_BODY_PART

        else:
            try:
                body_part_enum = BodyPartType[code_body]
                body_parts_score[body_part_enum] = body_parts_score.get(body_part_enum, 0) + SCORE_PER_WORKOUT_BODY_PART
            except ValueError:
                continue

    if not body_parts_score:
        return

    enum_type_names = [bp.name for bp in body_parts_score]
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

    attribute_counts = _calculate_attribute_counts([request])

    _update_or_create_body_scores(user_id, tenant_id, body_parts_score, attribute_counts, existing_score_map, db)


def update_scores_from_workout_routine(
    current_user: CurrentUser,
    request: UpdateRoutineWorkoutDuration,
    routine: RoutineActivityModel,
    existing_workout_activities: List[WorkoutActivityModel],
    db: Session,
):
    workout_need_update_requests = _get_workouts_need_updated(request, existing_workout_activities)
    if not workout_need_update_requests:
        return

    body_parts_score = _calculate_body_parts_score_from_routine(routine)

    body_parts_score = _calculate_body_parts_score_from_workouts(workout_need_update_requests, body_parts_score)

    if not body_parts_score:
        return

    user_id = current_user.user_id
    tenant_id = current_user.tenant.id
    today = datetime.now(timezone.utc)

    enum_type_names = [bp.name for bp in body_parts_score]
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

    workout_requests = [w for w in request.workouts if w.is_done]
    attribute_counts = _calculate_attribute_counts(workout_requests)

    _update_or_create_body_scores(user_id, tenant_id, body_parts_score, attribute_counts, existing_score_map, db)


def _calculate_body_parts_score_from_routine(routine: RoutineActivityModel) -> dict:
    """Calculate body part scores from routine body parts."""
    body_parts_score = {}

    if not routine.body_parts:
        return body_parts_score

    for part_request in routine.body_parts:
        code_body = get_code_from_name(part_request)
        children = get_children(code_body)

        if children:
            for item in children:
                leaf_nodes = get_all_child(item)
                for child in leaf_nodes:
                    body_part_enum = BodyPartType[child]
                    body_parts_score[body_part_enum] = body_parts_score.get(body_part_enum, 0) + SCORE_PER_WORKOUT_ROUTINE
        else:
            try:
                body_part_enum = BodyPartType[code_body]
                body_parts_score[body_part_enum] = body_parts_score.get(body_part_enum, 0) + SCORE_PER_WORKOUT_ROUTINE
            except ValueError:
                continue

    return body_parts_score


def _get_workouts_need_updated(
    request: UpdateRoutineWorkoutDuration, existing_workout_activities: List[WorkoutActivityModel]
) -> List:
    """Get workouts that need score updates."""
    workout_requests = [w for w in request.workouts if w.is_done]

    if not request.workout_session_id:
        return workout_requests

    workout_exists_done = [w for w in existing_workout_activities if w.is_done]

    if not workout_exists_done:
        return workout_requests

    existing_uuids = {workout.uuid_wrs for workout in workout_exists_done}
    return [item for item in workout_requests if item.id not in existing_uuids]


def _calculate_body_parts_score_from_workouts(workouts: List, body_parts_score: dict) -> dict:
    """Calculate and merge body part scores from workout activities."""
    for workout in workouts:
        if not workout.bodyparts:
            continue

        for body_part in workout.bodyparts:
            if not body_part:
                continue

            part_name = getattr(body_part, "name", "").lower()
            code_body = get_code_from_name(part_name)
            children = get_children(code_body)

            if children:
                for item in children:
                    leaf_nodes = get_all_child(item)
                    for child in leaf_nodes:
                        body_part_enum = BodyPartType[child]
                        body_parts_score[body_part_enum] = body_parts_score.get(body_part_enum, 0) + SCORE_PER_WORKOUT_ROUTINE
            else:
                try:
                    body_part_enum = BodyPartType[code_body]
                    body_parts_score[body_part_enum] = body_parts_score.get(body_part_enum, 0) + SCORE_PER_WORKOUT_ROUTINE
                except ValueError:
                    continue

    return body_parts_score


def _calculate_attribute_counts(workouts: List) -> dict:
    """Calculate performance attribute counts from workouts."""
    attribute_counts = {}

    for workout in workouts:
        for attr in workout.performances:
            attr_name = getattr(attr, "name", None)
            if attr_name:
                try:
                    attr_enum = WorkoutAttribute(attr_name).name
                    attribute_counts[attr_enum] = attribute_counts.get(attr_enum, 0) + 1
                except ValueError:
                    continue

    return attribute_counts


def _update_or_create_body_scores(
    user_id: str, tenant_id: str, body_parts_score: dict, attribute_counts: dict, existing_score_map: dict, db: Session
):
    today = datetime.now(timezone.utc)

    for body_part_type, score_increment in body_parts_score.items():
        current_time = datetime.now(timezone.utc)
        enum_type_name = body_part_type.name
        existing_score = existing_score_map.get(enum_type_name)

        if existing_score:
            if existing_score.score < MAX_DAILY_WORKOUT_SCORE:
                existing_score.score = min(MAX_DAILY_WORKOUT_SCORE, existing_score.score + score_increment)

            current_attrs = parse_attributes(str(existing_score.attributes))
            attrs_dict = current_attrs[0] if isinstance(current_attrs, list) and current_attrs else {}

            for attr, count in attribute_counts.items():
                attrs_dict[attr] = attrs_dict.get(attr, 0) + count

            existing_score.attributes = list_to_json([attrs_dict])
            existing_score.updated_at = current_time
        else:
            db.add(
                UserBodyScore(
                    user_id=user_id,
                    tenant_id=tenant_id,
                    type=enum_type_name,
                    score=score_increment,
                    start_date=today.date(),
                    attributes=list_to_json([attribute_counts]),
                    created_at=current_time,
                    updated_at=current_time,
                )
            )
