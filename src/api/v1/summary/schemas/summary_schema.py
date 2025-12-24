from datetime import date, datetime
from typing import List, Optional

from src.core.commons.camel_case_model import CamelCaseModel
from src.core.constants.data_constants import UTC_FORMAT


class RadarData(CamelCaseModel):
    name: str
    name_en: Optional[str] = None
    score: float
    workout_count: float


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


class BMIMonthly(CamelCaseModel):
    month: str
    height: float
    weight: float


class BMIChartData(CamelCaseModel):
    current_bmi: Optional[float] = None
    current_height: Optional[float] = None
    current_weight: Optional[float] = None
    bmi_category: str
    chart_data: List[BMIMonthly]


class BloodSugarItem(CamelCaseModel):
    after_meal: Optional[int] = None
    fasting: Optional[int] = None


class BloodSugarMonthly(CamelCaseModel):
    month: str
    after_meal: int
    fasting: int


class BloodSugarChartData(CamelCaseModel):
    current_blood_sugar: Optional[int] = None
    current_after_meal: Optional[int] = None
    current_fasting: Optional[int] = None
    blood_sugar_category: str
    chart_data: List[BloodSugarMonthly]


class BloodPressureItem(CamelCaseModel):
    systolic: int
    diastolic: int


class BloodPressureMonthly(CamelCaseModel):
    month: str
    systolic: int
    diastolic: int


class BloodPressureChartData(CamelCaseModel):
    current_systolic: Optional[int] = None
    current_diastolic: Optional[int] = None
    blood_pressure_category: str
    chart_data: List[BloodPressureMonthly]


class BodyPartScore(CamelCaseModel):
    type: str
    name: str
    score: float
    region: Optional[str] = None
    parent_region: Optional[str] = None
    region_classification: Optional[str] = None
    attributes: Optional[List[str]] = None


class BodyScoreData(CamelCaseModel):
    total_health_balance: float
    current_at: datetime
    body_parts: List[BodyPartScore]

    class Config:
        json_encoders = {datetime: lambda v: v.strftime(UTC_FORMAT)}
