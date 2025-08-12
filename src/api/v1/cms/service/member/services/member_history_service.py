from typing import List

from sqlalchemy.orm import Session

from src.api.auth.schemas.auth_schemas import CurrentUser
from src.api.v1.cms.service.member.schemas.member_history_schema import (
    MemberInfoHistory,
    MemberSummaryFilter,
)
from src.api.v1.summary.schemas.summary_schema import (
    BloodPressureChartData,
    BloodSugarChartData,
    BMIChartData,
    BodyScoreData,
    RadarData,
    StepRecordChartData,
    WorkoutTimeChartData,
)
from src.api.v1.summary.services import summary_service
from src.core.commons.error_message_commons import MISSING_START_AND_END_DATE
from src.core.enums.enums import Role
from src.core.exception.application_exceptions import ValidationException


def get_member_radar_chart(user_id: str, request: MemberSummaryFilter, current_user: CurrentUser, db: Session) -> List[RadarData]:
    if request.start_date is None or request.end_date is None:
        raise ValidationException(MISSING_START_AND_END_DATE)

    member_info = MemberInfoHistory(id=user_id, belong_id=request.belong_id, role=Role.USER_PLAYER.value[0])
    radars_data = summary_service.get_radar_data(request.start_date, request.end_date, current_user, db, member_info)
    return radars_data


def get_member_workout_time_chart(
    user_id: str, request: MemberSummaryFilter, current_user: CurrentUser, db: Session
) -> WorkoutTimeChartData:
    if request.start_date is None or request.end_date is None:
        raise ValidationException(MISSING_START_AND_END_DATE)

    member_info = MemberInfoHistory(id=user_id, belong_id=request.belong_id, role=Role.USER_PLAYER.value[0])
    workout_time = summary_service.get_workout_time_chart(request.start_date, request.end_date, current_user, db, member_info)
    return workout_time


def get_member_recovery_chart(
    user_id: str, request: MemberSummaryFilter, current_user: CurrentUser, db: Session
) -> List[StepRecordChartData]:
    member_info = MemberInfoHistory(id=user_id, belong_id=request.belong_id, role=Role.USER_PLAYER.value[0])
    step_record = summary_service.get_recovery_chart(current_user, db, member_info)
    return step_record


def get_member_step_record_chart(
    user_id: str, request: MemberSummaryFilter, current_user: CurrentUser, db: Session
) -> List[StepRecordChartData]:
    member_info = MemberInfoHistory(id=user_id, belong_id=request.belong_id, role=Role.USER_PLAYER.value[0])
    step_record = summary_service.get_step_record_chart(current_user, db, member_info)
    return step_record


def get_member_bmi_chart(user_id: str, request: MemberSummaryFilter, current_user: CurrentUser, db: Session) -> BMIChartData:
    member_info = MemberInfoHistory(id=user_id, belong_id=request.belong_id, role=Role.USER_PLAYER.value[0])
    bmi_data = summary_service.get_bmi_chart(current_user, db, member_info)
    return bmi_data


def get_member_blood_sugar_chart(
    user_id: str, request: MemberSummaryFilter, current_user: CurrentUser, db: Session
) -> BloodSugarChartData:
    member_info = MemberInfoHistory(id=user_id, belong_id=request.belong_id, role=Role.USER_PLAYER.value[0])
    blood_sugar = summary_service.get_blood_sugar_chart(current_user, db, member_info)
    return blood_sugar


def get_member_blood_pressure_chart(
    user_id: str, request: MemberSummaryFilter, current_user: CurrentUser, db: Session
) -> BloodPressureChartData:
    member_info = MemberInfoHistory(id=user_id, belong_id=request.belong_id, role=Role.USER_PLAYER.value[0])
    blood_pressure = summary_service.get_blood_pressure_chart(current_user, db, member_info)
    return blood_pressure


def get_member_body_score(user_id: str, request: MemberSummaryFilter, current_user: CurrentUser, db: Session) -> BodyScoreData:
    member_info = MemberInfoHistory(id=user_id, belong_id=request.belong_id, role=Role.USER_PLAYER.value[0])
    body_score = summary_service.get_body_score(current_user, db, member_info)
    return body_score
