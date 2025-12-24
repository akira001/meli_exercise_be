import uuid
from datetime import datetime, timezone
from typing import List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.api.auth.schemas.auth_schemas import CurrentUser
from src.api.v1.workout.repository import workout_repository
from src.api.v1.workout.schemas.body_part_schema import (
    BodyPartDetail,
    BodyPartItem,
    BodyPartRegionDetail,
    BodyPartRegionItem,
    SortingBodyPartItem,
    UpdateWorkoutDuration,
)
from src.api.v1.workout.schemas.routine_schema import BodyPart
from src.api.v1.workout.services import list_to_json, update_scores_from_workout
from src.core.constants.exercise_area_constants import (
    EXERCISE_AREAS,
    get_all_child,
    get_code_from_name,
)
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

    if current_user.gender:
        for item in workout_body_part_region:
            if not item.medias:
                continue

            matching_media = next((media for media in item.medias if media.gender == current_user.gender), item.medias[0])
            item.medias = [matching_media]

    exercises_with_metadata = []
    for item in workout_body_part_region:
        tier, tag_count, representative_tag, name = _calculate_sorting_tier(item, region)

        sorting = SortingBodyPartItem(
            tier=tier,
            tag_count=tag_count,
            representative_tag=representative_tag,
        )
        item.sorting = sorting

        if item.bodyparts:
            item.bodyparts = _sort_body_part_item_by_region(item.bodyparts, region)

        exercises_with_metadata.append(item)

    hierarchy = _get_body_part_hierarchy()

    exercises_with_metadata.sort(
        key=lambda x: (
            x.sorting.tier,  # 1: tier (1, 2, 3)
            x.sorting.tag_count,  # 2: fewer tags = higher rank
            hierarchy.get(x.sorting.representative_tag, 999),  # 3: hierarchy priority
            x.name or "",  # 4: alphabetical
        )
    )

    return exercises_with_metadata


def _calculate_sorting_tier(exercise: BodyPartRegionDetail, current_region: str) -> tuple[int, int, str, str]:
    body_part_requests: List[BodyPart] = exercise.bodyparts

    # Extract body part names from BodyPart objects
    body_part_names = [bp.name for bp in body_part_requests if bp.name]

    # Tier 1: Exercises tagged only with current region
    if len(body_part_names) == 1 and body_part_names[0] == current_region:
        return (1, 1, current_region, exercise.name or "")

    has_current_region = current_region in body_part_names
    if has_current_region:
        # Tier 2: Exercises tagged with current region and other parts
        return (2, len(body_part_names), current_region, exercise.name or "")
    else:
        # Tier 3: Exercises tagged with subparts of current region
        representative_tag = _get_representative_tag(body_part_names, current_region)
        if representative_tag:
            return (3, len(body_part_names), representative_tag, exercise.name or "")

    # Default: lowest priority
    return (4, len(body_part_names), "", exercise.name or "")


def _get_representative_tag(tags: List[str], current_region: str) -> Optional[str]:
    # Select the highest-ranking subpart tag
    region_code = get_code_from_name(current_region)
    if not region_code:
        return None

    # Get all child areas of the current region
    child_codes = get_all_child(region_code)
    child_names = [EXERCISE_AREAS[code].name_kr for code in child_codes if code in EXERCISE_AREAS]

    valid_tags = [tag for tag in tags if tag in child_names or tag == current_region]

    if not valid_tags:
        return None

    # Sort by hierarchy level (lower level = higher priority)
    hierarchy = _get_body_part_hierarchy()
    valid_tags.sort(key=lambda x: hierarchy.get(x, 999))

    return valid_tags[0] if valid_tags else None


def _get_body_part_hierarchy() -> dict[str, int]:
    # Define hierarchy priority for body parts
    hierarchy = {}
    for code, area in EXERCISE_AREAS.items():
        hierarchy[area.name_kr] = area.level

    return hierarchy


def _sort_body_part_item_by_region(body_parts: List[BodyPart], current_region: str) -> List[BodyPart]:
    if not body_parts:
        return body_parts

    body_part_names = [bp.name for bp in body_parts if bp.name]
    if not body_part_names:
        return body_parts

    prioritized_names = _prioritize_body_part_item_names(body_part_names, current_region)

    name_to_priority = {name: idx for idx, name in enumerate(prioritized_names)}

    sorted_body_parts = sorted(body_parts, key=lambda bp: name_to_priority.get(bp.name, 999))

    return sorted_body_parts


def _get_body_part_item_hierarchy() -> dict[str, int]:
    return {area.name_kr: idx + 1 for idx, (code, area) in enumerate(EXERCISE_AREAS.items())}


def _prioritize_body_part_item_names(body_part_names: List[str], current_region: str) -> List[str]:
    hierarchy = _get_body_part_item_hierarchy()
    region_code = get_code_from_name(current_region)
    child_names = set()

    if region_code:
        child_codes = get_all_child(region_code)
        child_names = {EXERCISE_AREAS[code].name_kr for code in child_codes if code in EXERCISE_AREAS}

    def sort_key(name: str) -> tuple[int, int, str]:
        level = hierarchy.get(name, 999)
        if name == current_region:
            return (0, level, name)
        elif name in child_names:
            return (1, level, name)
        else:
            return (2, level, name)

    return sorted(body_part_names, key=sort_key)


def get_progress_duration(body_parts, current_user, db):
    workout_ids = [item.id for item in body_parts]

    workout_models = workout_repository.get_progress_workout_body_part(workout_ids, current_user, db)

    duration_map = {item.uuid_wrs: item.progress_duration for item in workout_models}

    for workout in body_parts:
        if workout.id in duration_map:
            workout.progress_duration = duration_map[workout.id]


def update_workout_duration(request: UpdateWorkoutDuration, current_user: CurrentUser, db: Session):
    today = datetime.now(timezone.utc)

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
        body_part_region=request.body_part_region,
    )

    if request.is_done:
        update_scores_from_workout(current_user, request, db)

    db.add(workout)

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
        workout.body_part_region = request.body_part_region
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
            body_part_region=request.body_part_region,
            created_at=current_time,
            updated_at=current_time,
        )
        db.add(workout)

    db.commit()
    return workout.uuid
