from typing import List

from sqlalchemy.orm import Session

from src.api.auth.schemas.auth_schemas import CurrentUser
from src.api.v1.workout.schemas.body_part_schema import (
    BodyPartDetail,
    BodyPartItem,
    BodyPartRegionDetail,
    BodyPartRegionItem,
)
from src.wrs.api import bodypart as external_service


def get_body_part_by_id(
    body_part_id: str, current_user: CurrentUser, db: Session
) -> List[BodyPartDetail]:
    body_parts: List[BodyPartDetail] = external_service.get_body_part_by_id(
        body_part_id
    )
    return body_parts


def get_body_part(
    params: dict, current_user: CurrentUser, db: Session
) -> List[BodyPartItem]:
    body_parts: List[BodyPartItem] = external_service.get_body_part(params)
    return body_parts


def get_body_part_region(
    current_user: CurrentUser, db: Session
) -> List[BodyPartRegionItem]:
    body_parts: List[BodyPartRegionItem] = external_service.get_body_part_region()
    return body_parts


def get_workout_by_body_part_region(
    region: str, current_user: CurrentUser, db: Session
) -> List[BodyPartRegionDetail]:
    workout_body_part_region: List[BodyPartRegionDetail] = (
        external_service.get_workout_by_body_part_region(region)
    )
    return workout_body_part_region
