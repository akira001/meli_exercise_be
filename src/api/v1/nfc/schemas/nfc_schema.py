import datetime
from typing import List, Optional

from pydantic import field_serializer

from src.api.v1.exercise.schemas.exercise_schemas import UserInfo
from src.api.v1.summary.schemas.summary_schema import (
    BloodPressureChartData,
    BloodSugarChartData,
    BMIChartData,
    BodyScoreData,
    RadarData,
)
from src.core.commons.camel_case_model import CamelCaseModel


class StepCountInfo(CamelCaseModel):
    today: int = 0
    average: int = 0


class Top5Workout(CamelCaseModel):
    body_part: str
    count: int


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
        if v is None:
            return None
        if v.tzinfo is None:
            v = v.replace(tzinfo=datetime.timezone.utc)
        return v.strftime("%Y-%m-%dT%H:%M:%S.%f")[:-4] + "Z"


class NfcSessionResponse(CamelCaseModel):
    id: str
    user_id: str
    room_id: str
    created_at: Optional[datetime.datetime] = None
    expires_at: Optional[datetime.datetime] = None
    last_read_at: Optional[datetime.datetime] = None

    @field_serializer("created_at", "expires_at", "last_read_at")
    def serialize_datetime(self, v: Optional[datetime.datetime], _info) -> Optional[str]:
        if v is None:
            return None
        if v.tzinfo is None:
            v = v.replace(tzinfo=datetime.timezone.utc)
        return v.strftime("%Y-%m-%dT%H:%M:%S.%f")[:-4] + "Z"


class WorkoutSummary(CamelCaseModel):
    # 수술/진단정보에 무릎인공관절치환술이 있다면 재활 시작 이후 누적 운동
    cumulative_workout_count_after_last_surgery: Optional[int] = None
    cumulative_workout_duration_after_last_surgery: Optional[int] = None  # 초
    # 주 평균 운동
    average_workout_count_per_week: int = 0
    average_workout_duration_per_week: int = 0  # 초
    # 일 평균 운동
    average_workout_count_per_day: int = 0
    average_workout_duration_per_day: int = 0  # 초
    # 일 평균 걸음수
    average_step_count_per_day: int = 0


class HourlyStepData(CamelCaseModel):
    hour: int  # 0-23
    step_count: int = 0
    distance_m: int = 0  # 미터
    speed_kmh: float = 0.0  # km/h


class NfcRoomResponse(CamelCaseModel):
    expires_at: Optional[datetime.datetime] = None
    basic_info: UserInfo
    bmi: BMIChartData
    blood_sugar: BloodSugarChartData
    blood_pressure: BloodPressureChartData
    radar_chart: List[RadarData]
    body_score: BodyScoreData
    step_count_info: StepCountInfo
    top5_workouts: List[Top5Workout]
    workout_summary: WorkoutSummary
    hourly_step_data: List[HourlyStepData]

    @field_serializer("expires_at")
    def serialize_expires_at(self, v: Optional[datetime.datetime], _info) -> Optional[str]:
        if v is None:
            return None
        if v.tzinfo is None:
            v = v.replace(tzinfo=datetime.timezone.utc)
        return v.strftime("%Y-%m-%dT%H:%M:%S.%f")[:-4] + "Z"
