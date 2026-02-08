from datetime import datetime
from typing import List, Optional

from pydantic import Field

from src.api.v1.workout.schemas.routine_schema import (
    BodyPartWorkoutItem,
    EquipmentWorkoutItem,
    PerformanceWorkoutItem,
)
from src.core.commons.camel_case_model import CamelCaseModel


class WorkoutBodyPartHistory(CamelCaseModel):
    id: str
    progress_duration: int
    updated_at: datetime
    thumbnail: str = ""
    duration: int = 0
    performances: List[PerformanceWorkoutItem] = Field(default_factory=list)
    body_parts: List[BodyPartWorkoutItem] = Field(default_factory=list)
    equipments: List[EquipmentWorkoutItem] = Field(default_factory=list)
    is_done: bool
    body_part_region: str = ""

    class Config:
        json_encoders = {datetime: lambda v: v.strftime("%Y-%m-%dT%H:%M:%SZ")}


class WorkoutHistory(CamelCaseModel):
    id: str
    progress_duration: int
    updated_at: datetime
    performances: List[PerformanceWorkoutItem] = Field(default_factory=list)
    body_parts: List[BodyPartWorkoutItem] = Field(default_factory=list)
    equipments: List[EquipmentWorkoutItem] = Field(default_factory=list)
    is_done: bool

    class Config:
        json_encoders = {datetime: lambda v: v.strftime("%Y-%m-%dT%H:%M:%SZ")}


class RoutineHistory(CamelCaseModel):
    id: str
    id_wrs: str
    updated_at: Optional[datetime] = None
    thumbnail: str = ""
    duration: int = 0
    performances: List[str] = Field(default_factory=list)
    body_parts: List[str] = Field(default_factory=list)
    equipments: List[str] = Field(default_factory=list)
    division_type: str
    workouts: Optional[List[WorkoutHistory]] = Field(default_factory=list)

    class Config:
        json_encoders = {datetime: lambda v: v.strftime("%Y-%m-%dT%H:%M:%SZ")}


class MyHistory(CamelCaseModel):
    workouts: Optional[List[WorkoutBodyPartHistory]] = Field(default_factory=list)
    routines: Optional[List[RoutineHistory]] = Field(default_factory=list)
