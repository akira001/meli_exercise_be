from typing import List, Optional

from pydantic import BaseModel

from src.core.commons.camel_case_model import CamelCaseModel
from src.core.enums.enums import DifficultyLevel


class Coaching(BaseModel):
    position: Optional[int] = None
    instruction: Optional[str] = None
    loading: Optional[str] = None


class Media(BaseModel):
    mediaType: Optional[str] = None
    bpm: Optional[int] = None
    countPerSet: Optional[int] = None
    side: Optional[str] = None
    gender: Optional[str] = None
    media: Optional[str] = None
    thumbnail: Optional[str] = None
    duration: Optional[int] = None
    sizeLow: Optional[int] = None
    sizeNormal: Optional[int] = None
    coachings: Optional[List[Coaching]] = None


class EquipmentDetail(BaseModel):
    id: Optional[str] = None
    name: Optional[str] = None
    nameEn: Optional[str] = None
    substitute: Optional[str] = None


class BodyPart(BaseModel):
    id: Optional[str] = None
    name: Optional[str] = None
    nameEn: Optional[str] = None
    region: Optional[str] = None
    area: Optional[str] = None
    bodypartType: Optional[str] = None


class Performance(BaseModel):
    id: Optional[str] = None
    name: Optional[str] = None
    speedDifficulty: Optional[str] = None


class Workout(CamelCaseModel):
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
    equipments: Optional[List[EquipmentDetail]] = None
    bodyparts: Optional[List[BodyPart]] = None
    performances: Optional[List[Performance]] = None


class RoutineItem(CamelCaseModel):
    id: Optional[str] = None
    id_wrs: Optional[str] = None
    name: Optional[str] = (None,)
    performances: Optional[List[str]] = None
    bodyparts: Optional[List[str]] = None
    thumbnail: Optional[str] = None
    duration: Optional[int] = None
    equipments: Optional[List[str]] = None
    workouts: Optional[List[Workout]] = None
    division_type: Optional[str] = None
    routine_type: Optional[str] = None
    primary_bodypart: Optional[str] = None
    primary_performance: Optional[str] = None


class FeedbackOutcome(CamelCaseModel):
    routine_id: str
    difficulty_level: DifficultyLevel
    reason: Optional[str] = None


class PerformanceWorkoutItem(CamelCaseModel):
    id: str
    name: str


class BodyPartWorkoutItem(CamelCaseModel):
    id: str
    name: str


class EquipmentWorkoutItem(CamelCaseModel):
    id: str
    name: str


class WorkoutItem(CamelCaseModel):
    id: str
    progress_duration: int = 0
    is_done: bool
    performances: Optional[List[PerformanceWorkoutItem]] = None
    bodyparts: Optional[List[BodyPartWorkoutItem]] = None
    equipments: Optional[List[EquipmentWorkoutItem]] = None


class UpdateRoutineWorkoutDuration(CamelCaseModel):
    id: str
    id_wrs: str
    performances: Optional[List[str]] = None
    bodyparts: Optional[List[str]] = None
    thumbnail: Optional[str] = None
    duration: Optional[int] = None
    equipments: Optional[List[str]] = None
    division_type: Optional[str] = None
    workouts: List[WorkoutItem]
    workout_session_id: str


class PerformanceRoutineItemWrs(CamelCaseModel):
    id: Optional[str] = None
    name: Optional[str] = None
    nameEn: Optional[str] = None


class BodyPartRoutineItemWrs(CamelCaseModel):
    id: Optional[str] = None
    name: Optional[str] = None
    nameEn: Optional[str] = None


class RoutineItemWrs(CamelCaseModel):
    id: Optional[str] = None
    name: Optional[str] = None
    thumbnail: Optional[str] = None
    duration: Optional[int] = None
    performances: Optional[List[PerformanceRoutineItemWrs]] = None
    bodyparts: Optional[List[BodyPartRoutineItemWrs]] = None
    equipments: Optional[List[str]] = None
    workouts: Optional[List[Workout]] = None
    routineType: Optional[str] = None
    primaryBodypart: Optional[str] = None
    primaryPerformance: Optional[str] = None
