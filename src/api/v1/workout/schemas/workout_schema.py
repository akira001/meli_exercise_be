from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel

from src.core.commons.camel_case_model import CamelCaseModel


class WorkoutDetail(BaseModel):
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


class WorkoutItem(CamelCaseModel):
    id: str
    progress_duration: int = 0


class UpdateRoutineWorkoutDuration(CamelCaseModel):
    id: str
    performances: Optional[List[str]] = None
    bodyparts: Optional[List[str]] = None
    thumbnail: Optional[str] = None
    duration: Optional[int] = None
    equipments: Optional[List[str]] = None
    workouts: List[WorkoutItem]


class WorkoutOutcome(CamelCaseModel):
    workout_id: str
    activity_realm: str = "workout"
    start_at: datetime
    end_at: datetime
    progress: int
