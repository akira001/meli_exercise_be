from typing import List

from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette import status

from src.api.auth.schemas.auth_schemas import CurrentUser
from src.api.v1.cms.service.member.schemas.member_history_schema import (
    ActivityFilterParams,
    MemberAccessLog,
    MemberHealthHistory,
    MemberInfoHistory,
    MemberSummaryFilter,
    MemberWorkoutHistory,
)
from src.api.v1.history.services import parse_json_list
from src.api.v1.summary.schemas.summary_schema import (
    BloodPressureChartData,
    BloodSugarChartData,
    BMIChartData,
    BodyScoreData,
    RadarData,
    RecoveryChartData,
    StepRecordChartData,
    WorkoutTimeChartData,
)
from src.api.v1.summary.services import summary_service
from src.api.v1.workout.schemas.routine_schema import (
    BodyPartWorkoutItem,
    PerformanceWorkoutItem,
)
from src.core.commons.error_message_commons import MISSING_START_AND_END_DATE
from src.core.commons.response_commons import Message, PaginatedResponse
from src.core.enums.enums import (
    BloodPressureType,
    BloodSugarType,
    ExerciseDivisionType,
    ExerciseType,
    HealthHistoryType,
    Role,
)
from src.core.exception.application_exceptions import ValidationException
from src.core.models.models import (
    AccessLogModel,
    HealthHistoryModel,
    RoutineModel,
    WorkoutModel,
)


def get_member_workout_history(
    user_id: str, request: ActivityFilterParams, current_user: CurrentUser, db: Session
) -> PaginatedResponse:
    page = request.page
    size = request.size
    skip = (page - 1) * size

    member_tenant_id = request.belong_id
    workout_history = get_individual_workout_history(user_id, member_tenant_id, db)
    routine_history = get_routine_history(user_id, member_tenant_id, db)
    combined_history = sorted(workout_history + routine_history, key=lambda x: x.update_at, reverse=True)
    total = len(combined_history)

    start_index = skip
    end_index = skip + size
    history_final = combined_history[start_index:end_index]

    return PaginatedResponse(
        message=Message(code=status.HTTP_200_OK),
        page=page,
        size=size,
        total=total,
        data=history_final,
    )


def get_individual_workout_history(user_id: str, tenant_id: str, db: Session) -> List[MemberWorkoutHistory]:
    results = []
    workout_individual_models = (
        db.execute(
            select(WorkoutModel).where(
                WorkoutModel.user_id == user_id,
                WorkoutModel.tenant_id == tenant_id,
                WorkoutModel.routine_id.is_(None),
            )
        )
        .scalars()
        .all()
    )

    for item in workout_individual_models:
        information = []
        if item.performances is not None:
            performances = parse_json_list(item.performances, PerformanceWorkoutItem)
            information.extend([performance.name for performance in performances])
        if item.body_parts is not None:
            body_parts = parse_json_list(item.body_parts, BodyPartWorkoutItem)
            information.extend([body_part.name for body_part in body_parts])

        if item.duration is not None and item.duration > 0:
            progress_rate = round((item.progress_duration / item.duration) * 100, 1)
        else:
            progress_rate = 0

        results.append(
            MemberWorkoutHistory(
                division=ExerciseDivisionType.INDIVIDUAL.name or "",
                type=ExerciseType.WORKOUT.name or "",
                information=information,
                combinations=1,
                total_duration=item.duration or 0,
                progress_duration=item.progress_duration or 0,
                progress_rate=progress_rate or 0.0,
                feedback="",
                update_at=item.created_at or None,
            )
        )
    return results


def get_routine_history(user_id: str, tenant_id: str, db: Session) -> List[MemberWorkoutHistory]:
    results = []
    routine_models = (
        db.execute(
            select(RoutineModel).where(
                RoutineModel.user_id == user_id,
                RoutineModel.tenant_id == tenant_id,
            )
        )
        .scalars()
        .all()
    )
    if not routine_models:
        return results

    routine_ids = [item.uuid for item in routine_models]

    workout_models = (
        db.execute(
            select(WorkoutModel).where(
                WorkoutModel.user_id == user_id,
                WorkoutModel.tenant_id == tenant_id,
                WorkoutModel.routine_id.in_(routine_ids),
            )
        )
        .scalars()
        .all()
    )
    routine_workout_map = {}
    for item in workout_models:
        if item.routine_id not in routine_workout_map:
            routine_workout_map[item.routine_id] = []
        routine_workout_map[item.routine_id].append(item)

    for item in routine_models:
        information = []
        if item.performances:
            information.extend(item.performances)
        if item.body_parts:
            information.extend(item.body_parts)

        combinations = 0
        progress_duration = 0
        if item.uuid in routine_workout_map:
            workouts = routine_workout_map[item.uuid]
            combinations = len(workouts)
            for workout in workouts:
                progress_duration += workout.progress_duration

        if item.duration is not None and item.duration > 0:
            progress_rate = round((progress_duration / item.duration) * 100, 1)
        else:
            progress_rate = 0

        results.append(
            MemberWorkoutHistory(
                division=item.division_type or "",
                type=ExerciseType.ROUTINE.name or "",
                information=information,
                combinations=combinations or 0,
                total_duration=item.duration or 0,
                progress_duration=progress_duration or 0,
                progress_rate=progress_rate or 0.0,
                feedback=item.feedback_difficulty_level or "",
                update_at=item.created_at or None,
            )
        )

    return results


def get_bmi_history(user_id: str, request: ActivityFilterParams, current_user: CurrentUser, db: Session) -> PaginatedResponse:
    page = request.page
    size = request.size
    skip = (page - 1) * size

    base_query = query_health_history_member(user_id, request.belong_id, HealthHistoryType.BMI, db)
    bmi_list_pagination = base_query.offset(skip).limit(size).all()
    total = base_query.count()

    bmi_list_final = []
    for bmi in bmi_list_pagination:
        bmi_list_final.extend(
            [
                MemberHealthHistory(
                    division=HealthHistoryType.BMI,
                    type="HEIGHT",
                    value=bmi.metric_primary or 0,
                    created_at=bmi.created_at,
                ),
                MemberHealthHistory(
                    division=HealthHistoryType.BMI,
                    type="WEIGHT",
                    value=bmi.metric_secondary or 0,
                    created_at=bmi.created_at,
                ),
            ]
        )

    return PaginatedResponse(
        message=Message(code=status.HTTP_200_OK),
        page=page,
        size=size,
        total=total,
        data=bmi_list_final,
    )


def get_blood_sugar_history(
    user_id: str, request: ActivityFilterParams, current_user: CurrentUser, db: Session
) -> PaginatedResponse:
    page = request.page
    size = request.size
    skip = (page - 1) * size

    base_query = query_health_history_member(user_id, request.belong_id, HealthHistoryType.BLOOD_SUGAR, db)
    blood_sugar_list_pagination = base_query.offset(skip).limit(size).all()
    total = base_query.count()

    blood_sugar_list_final = []
    for item in blood_sugar_list_pagination:
        primary_valid = item.metric_primary is not None and item.metric_primary != 0
        secondary_valid = item.metric_secondary is not None and item.metric_secondary != 0

        if primary_valid:
            blood_sugar_list_final.append(
                MemberHealthHistory(
                    division=HealthHistoryType.BLOOD_SUGAR,
                    type=BloodSugarType.AFTER_MEAL,
                    value=item.metric_primary,
                    created_at=item.created_at,
                )
            )

        if secondary_valid:
            blood_sugar_list_final.append(
                MemberHealthHistory(
                    division=HealthHistoryType.BLOOD_SUGAR,
                    type=BloodSugarType.FASTING,
                    value=item.metric_secondary,
                    created_at=item.created_at,
                )
            )

    return PaginatedResponse(
        message=Message(code=status.HTTP_200_OK),
        page=page,
        size=size,
        total=total,
        data=blood_sugar_list_final,
    )


def get_blood_pressure_history(
    user_id: str, request: ActivityFilterParams, current_user: CurrentUser, db: Session
) -> PaginatedResponse:
    page = request.page
    size = request.size
    skip = (page - 1) * size

    base_query = query_health_history_member(user_id, request.belong_id, HealthHistoryType.BLOOD_PRESSURE, db)
    blood_pressure_list_pagination = base_query.offset(skip).limit(size).all()
    total = base_query.count()

    blood_pressure_list_final = []
    for item in blood_pressure_list_pagination:
        blood_pressure_list_final.extend(
            [
                MemberHealthHistory(
                    division=HealthHistoryType.BLOOD_PRESSURE,
                    type=BloodPressureType.SYSTOLIC,
                    value=item.metric_primary if item.metric_primary else 0,
                    created_at=item.created_at,
                ),
                MemberHealthHistory(
                    division=HealthHistoryType.BLOOD_PRESSURE,
                    type=BloodPressureType.SYSTOLIC,
                    value=item.metric_secondary if item.metric_secondary else 0,
                    created_at=item.created_at,
                ),
            ]
        )

    return PaginatedResponse(
        message=Message(code=status.HTTP_200_OK),
        page=page,
        size=size,
        total=total,
        data=blood_pressure_list_final,
    )


def query_health_history_member(user_id: str, tenant_id: str, health_type: HealthHistoryType, db: Session):
    query = (
        db.query(HealthHistoryModel)
        .filter(
            HealthHistoryModel.user_id == user_id,
            HealthHistoryModel.tenant_id == tenant_id,
            HealthHistoryModel.type == health_type.value,
        )
        .order_by(HealthHistoryModel.created_at.desc())
    )
    return query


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
) -> RecoveryChartData:
    member_info = MemberInfoHistory(id=user_id, belong_id=request.belong_id, role=Role.USER_PLAYER.value[0])
    recovery = summary_service.get_recovery_chart(current_user, db, member_info)
    return recovery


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


def get_member_access_log(
    user_id: str, request: ActivityFilterParams, current_user: CurrentUser, db: Session
) -> PaginatedResponse:
    page = request.page
    size = request.size
    skip = (page - 1) * size

    base_query = (
        db.query(AccessLogModel)
        .filter(
            AccessLogModel.user_id == user_id,
            AccessLogModel.tenant_id == request.belong_id,
        )
        .order_by(AccessLogModel.start_at.desc())
    )
    access_log_pagination = base_query.offset(skip).limit(size).all()
    total = base_query.count()

    access_log_final = []
    for item in access_log_pagination:
        spending_time = 0
        if item.end_at and item.start_at:
            spending_time = int((item.end_at - item.start_at).total_seconds())

        access_log_final.append(
            MemberAccessLog(
                country_code=item.country_code or "",
                time_zone=item.time_zone or "",
                start_at=item.start_at,
                spending_time=spending_time,
            )
        )

    return PaginatedResponse(
        message=Message(code=status.HTTP_200_OK),
        page=page,
        size=size,
        total=total,
        data=access_log_final,
    )
