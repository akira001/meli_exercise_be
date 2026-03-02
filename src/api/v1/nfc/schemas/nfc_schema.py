import datetime
from datetime import date
from typing import List, Optional

from pydantic import field_serializer

from src.api.v1.summary.schemas.summary_schema import BodyScoreData, RadarData
from src.core.commons.camel_case_model import CamelCaseModel


def _serialize_utc_datetime(v: Optional[datetime.datetime]) -> Optional[str]:
    if v is None:
        return None
    if v.tzinfo is None:
        v = v.replace(tzinfo=datetime.timezone.utc)
    return v.strftime("%Y-%m-%dT%H:%M:%S.%f")[:-4] + "Z"


# --- 기존 엔드포인트용 스키마 (create_nfc_room, get_nfc_session, get_nfc_room_history) ---


class NfcRoomHistory(CamelCaseModel):
    id: str
    user_id: str
    room_id: str
    created_at: Optional[datetime.datetime] = None
    expires_at: Optional[datetime.datetime] = None
    last_read_at: Optional[datetime.datetime] = None
    user_name: Optional[str] = None
    gender: Optional[str] = None
    date_of_birth: Optional[datetime.date] = None

    @field_serializer("created_at", "expires_at", "last_read_at")
    def serialize_datetime(self, v: Optional[datetime.datetime], _info) -> Optional[str]:
        return _serialize_utc_datetime(v)


class NfcSessionResponse(CamelCaseModel):
    id: str
    user_id: str
    room_id: str
    created_at: Optional[datetime.datetime] = None
    expires_at: Optional[datetime.datetime] = None
    last_read_at: Optional[datetime.datetime] = None

    @field_serializer("created_at", "expires_at", "last_read_at")
    def serialize_datetime(self, v: Optional[datetime.datetime], _info) -> Optional[str]:
        return _serialize_utc_datetime(v)


# --- 환자 데이터 응답 스키마 ---


class NfcBasicInfo(CamelCaseModel):
    name: str = ""
    date_of_birth: Optional[date] = None
    gender: str = ""
    previous_visited_at: Optional[str] = None
    total_visit_count: int = 0


class NfcTreatment(CamelCaseModel):
    id: Optional[str] = None
    name: str
    occurrence_date: Optional[date] = None
    protocol_status: str = ""


# --- BMI ---


class NfcBMICurrent(CamelCaseModel):
    bmi: float = 0.0
    height: float = 0.0
    weight: float = 0.0
    status: str = ""


class NfcBMIDiff(CamelCaseModel):
    weight: float = 0.0
    bmi: float = 0.0


class NfcBMILatestEntry(CamelCaseModel):
    entry_date: str = ""
    height: float = 0.0
    weight: float = 0.0


class NfcBMIMonthData(CamelCaseModel):
    month: str
    input_count: int = 0
    latest: List[NfcBMILatestEntry]


class NfcBMI(CamelCaseModel):
    current: NfcBMICurrent
    previous: dict = {}
    diff: NfcBMIDiff
    chart_data: List[NfcBMIMonthData]


# --- Blood Pressure ---


class NfcBloodPressureCurrent(CamelCaseModel):
    systolic: int = 0
    diastolic: int = 0
    status: str = ""


class NfcBloodPressureDiff(CamelCaseModel):
    systolic: int = 0
    diastolic: int = 0


class NfcBloodPressureLatestEntry(CamelCaseModel):
    entry_date: str = ""
    systolic: int = 0
    diastolic: int = 0


class NfcBloodPressureMonthData(CamelCaseModel):
    month: str
    input_count: int = 0
    latest: List[NfcBloodPressureLatestEntry]


class NfcBloodPressure(CamelCaseModel):
    current: NfcBloodPressureCurrent
    previous: dict = {}
    diff: NfcBloodPressureDiff
    chart_data: List[NfcBloodPressureMonthData]


# --- Blood Sugar ---


class NfcBloodSugarCurrent(CamelCaseModel):
    blood_sugar: int = 0
    after_meal: int = 0
    fasting: int = 0
    status: str = ""


class NfcBloodSugarDiff(CamelCaseModel):
    blood_sugar: int = 0
    after_meal: int = 0
    fasting: int = 0


class NfcBloodSugarLatestEntry(CamelCaseModel):
    entry_date: str = ""
    blood_sugar: int = 0
    after_meal: int = 0
    fasting: int = 0


class NfcBloodSugarMonthData(CamelCaseModel):
    month: str
    input_count: int = 0
    latest: List[NfcBloodSugarLatestEntry]


class NfcBloodSugar(CamelCaseModel):
    current: NfcBloodSugarCurrent
    previous: dict = {}
    diff: NfcBloodSugarDiff
    chart_data: List[NfcBloodSugarMonthData]


# --- Step Count ---


class NfcStepCountCurrent(CamelCaseModel):
    steps: int = 0
    status: str = ""


class NfcStepCountDiff(CamelCaseModel):
    steps: int = 0


class NfcDailyStep(CamelCaseModel):
    day: str
    step_count: int = 0


class NfcStepCount(CamelCaseModel):
    current: NfcStepCountCurrent
    previous: dict = {}
    diff: NfcStepCountDiff
    average_distance: float = 0.0
    average_velocity: float = 0.0
    latest: List[NfcDailyStep]


# --- Workout Summary ---


class NfcTop5Workout(CamelCaseModel):
    body_part: str
    count: int
    diff: Optional[int] = None


class NfcWorkoutSummary(CamelCaseModel):
    top5_workouts: List[NfcTop5Workout]
    average_workout_day_per_week: int = 0
    average_workout_duration_per_day: int = 0
    average_workout_count_per_day: int = 0
    healthy_group_average: int = 0
    cohort_average: int = 0
    my_average: int = 0


# --- Main Response ---


class NfcRoomResponse(CamelCaseModel):
    basic_info: NfcBasicInfo
    treatments: List[NfcTreatment]
    bmi: NfcBMI
    blood_pressure: NfcBloodPressure
    blood_sugar: NfcBloodSugar
    step_count: NfcStepCount
    radar_chart: List[RadarData]
    body_score: BodyScoreData
    workout_summary: NfcWorkoutSummary
