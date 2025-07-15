from datetime import date
from typing import Optional

from src.core.commons.camel_case_model import CamelCaseModel


class RadarData(CamelCaseModel):
    name: str
    score: int
    workout_count: int


class WorkoutTimeChartData(CamelCaseModel):
    my_average: int
    normal_group_average: int
    rehab_group_average: Optional[int] = None


class RecoveryChartData(CamelCaseModel):
    surgery_name: str
    surgery_date: date
    days_since_surgery: int
    protocol_duration_days: int
    recovery_rate: int


class StepRecordChartData(CamelCaseModel):
    hour: str
    total_steps: int
