from datetime import datetime
from typing import List, Optional

from src.core.commons.camel_case_model import CamelCaseModel


class WorkoutHistory(CamelCaseModel):
    id: str
    progress_duration: int
    updated_at: datetime


class RoutineHistory(CamelCaseModel):
    id: str
    performances: Optional[List[str]] = None
    body_parts: Optional[List[str]] = None
    equipments: Optional[List[str]] = None
    thumbnail: Optional[str] = None
    duration: Optional[int] = None
    updated_at: Optional[datetime] = None
    workouts: Optional[List[WorkoutHistory]] = None


class MyHistory(CamelCaseModel):
    workouts: Optional[List[WorkoutHistory]] = None
    routines: Optional[List[RoutineHistory]] = None
