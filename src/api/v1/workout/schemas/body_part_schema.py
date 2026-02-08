from datetime import datetime
from typing import List, Optional

from src.api.v1.workout.schemas.equipment_schema import EquipmentItem
from src.api.v1.workout.schemas.routine_schema import (
    BodyPart,
    BodyPartWorkoutItem,
    EquipmentWorkoutItem,
    Media,
    Performance,
    PerformanceWorkoutItem,
)
from src.core.commons.camel_case_model import CamelCaseModel


class WorkoutBodyPartItem(CamelCaseModel):
    id: Optional[str] = None
    workoutCode: Optional[str] = None
    name: Optional[str] = None
    officialName: Optional[str] = None
    workoutBase: Optional[str] = None
    workoutBaseName: Optional[str] = None
    image: Optional[str] = None
    thumbnail: Optional[str] = None
    difficulty: Optional[str] = None
    speedDifficulty: Optional[str] = None
    countPerSet: Optional[int] = None
    pose: Optional[str] = None
    effect: Optional[str] = None
    posture: Optional[str] = None
    howto: Optional[str] = None
    respiration: Optional[str] = None
    caution: Optional[str] = None
    explain: Optional[str] = None
    status: Optional[str] = None
    statusAt: Optional[datetime] = None
    dementiaWorkout: Optional[str] = None
    insertAt: Optional[datetime] = None
    updateAt: Optional[datetime] = None


class BodyPartItem(CamelCaseModel):
    id: Optional[str] = None
    name: Optional[str] = None
    region: Optional[str] = None
    area: Optional[str] = None
    bodypartType: Optional[str] = None


class BodyPartDetail(CamelCaseModel):
    id: Optional[str] = None
    workoutCode: Optional[str] = None
    name: Optional[str] = None
    officialName: Optional[str] = None
    workoutBase: Optional[str] = None
    workoutBaseName: Optional[str] = None
    image: Optional[str] = None
    thumbnail: Optional[str] = None
    difficulty: Optional[str] = None
    speedDifficulty: Optional[str] = None
    countPerSet: Optional[int] = None
    pose: Optional[str] = None
    effect: Optional[str] = None
    posture: Optional[str] = None
    howto: Optional[str] = None
    respiration: Optional[str] = None
    caution: Optional[str] = None
    explain: Optional[str] = None
    status: Optional[str] = None
    statusAt: Optional[datetime] = None
    dementiaWorkout: Optional[str] = None
    insertAt: Optional[datetime] = None
    updateAt: Optional[datetime] = None
    progress_duration: int = 0


class BodyPartRegionItem(CamelCaseModel):
    name: str


class SortingBodyPartItem(CamelCaseModel):
    tier: Optional[int] = None
    tag_count: Optional[int] = None
    representative_tag: Optional[str] = None


class BodyPartRegionDetail(CamelCaseModel):
    id: Optional[str] = None
    workoutCode: Optional[str] = None
    name: Optional[str] = None
    officialName: Optional[str] = None
    workoutBase: Optional[str] = None
    workoutBaseName: Optional[str] = None
    image: Optional[str] = None
    thumbnail: Optional[str] = None
    difficulty: Optional[str] = None
    speedDifficulty: Optional[str] = None
    countPerSet: Optional[int] = None
    pose: Optional[str] = None
    effect: Optional[str] = None
    posture: Optional[str] = None
    howto: Optional[str] = None
    respiration: Optional[str] = None
    caution: Optional[str] = None
    explain: Optional[str] = None
    status: Optional[str] = None
    medias: Optional[List[Media]] = None
    equipments: Optional[List[EquipmentItem]] = None
    bodyparts: Optional[List[BodyPart]] = None
    performances: Optional[List[Performance]] = None
    progress_duration: int = 0
    sorting: Optional[SortingBodyPartItem] = None


class UpdateWorkoutDuration(CamelCaseModel):
    workout_id: str
    progress_duration: int
    is_done: bool
    thumbnail: Optional[str] = None
    duration: Optional[int] = None
    performances: Optional[List[PerformanceWorkoutItem]] = None
    bodyparts: Optional[List[BodyPartWorkoutItem]] = None
    equipments: Optional[List[EquipmentWorkoutItem]] = None
    workout_session_id: str
    body_part_region: Optional[str] = None
