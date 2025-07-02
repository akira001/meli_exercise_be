from datetime import datetime
from typing import List, Optional

from pydantic import Field

from src.core.commons.camel_case_model import CamelCaseModel


class WorkoutBodyPartHistory(CamelCaseModel):
    id: str
    progress_duration: int
    updated_at: datetime
    thumbnail: str = ""
    duration: int = 0
    performances: List[str] = Field(default_factory=list)
    body_parts: List[str] = Field(default_factory=list)
    equipments: List[str] = Field(default_factory=list)


class WorkoutHistory(CamelCaseModel):
    id: str
    progress_duration: int
    updated_at: datetime


class RoutineHistory(CamelCaseModel):
    id: str
    updated_at: Optional[datetime] = None
    thumbnail: str = ""
    duration: int = 0
    performances: List[str] = Field(default_factory=list)
    body_parts: List[str] = Field(default_factory=list)
    equipments: List[str] = Field(default_factory=list)
    workouts: Optional[List[WorkoutHistory]] = Field(default_factory=list)


class MyHistory(CamelCaseModel):
    workouts: Optional[List[WorkoutBodyPartHistory]] = Field(default_factory=list)
    routines: Optional[List[RoutineHistory]] = Field(default_factory=list)
