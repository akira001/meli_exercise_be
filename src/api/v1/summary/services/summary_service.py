from datetime import date, datetime, time, timedelta, timezone
from typing import List, Optional, Tuple

from sqlalchemy import Date, and_, case, cast, desc, distinct, func, select
from sqlalchemy.orm import Session

from src.api.auth.schemas.auth_schemas import CurrentUser
from src.api.v1.cms.service.member.schemas.member_history_schema import (
    MemberInfoHistory,
)
from src.api.v1.exercise.services.exercise_services import calculate_protocol_status
from src.api.v1.history.services import parse_json_list
from src.api.v1.summary.repository.summary_repository import get_avg_step_count
from src.api.v1.summary.schemas.summary_schema import (
    BloodPressureChartData,
    BloodPressureItem,
    BloodPressureMonthly,
    BloodSugarChartData,
    BloodSugarItem,
    BloodSugarMonthly,
    BMIChartData,
    BMIMonthly,
    BodyPartScore,
    BodyScoreData,
    RadarData,
    RecoveryChartData,
    StepRecordChartData,
    WorkoutTimeChartData,
)
from src.api.v1.summary.services import (
    calculate_bmi,
    generate_12_months,
    get_blood_pressure_status,
    get_blood_sugar_status,
    get_bmi_status,
    parse_attributes_from_record,
)
from src.api.v1.workout.schemas.routine_schema import PerformanceWorkoutItem
from src.core.commons.error_message_commons import (
    AT_LEAST_ONE_BLOOD_SUGAR_MEASUREMENT_REQUIRED,
    USER_NOT_FOUND,
)
from src.core.constants.data_constants import (
    MAX_DAILY_WORKOUT_SCORE,
    SCORE_DEFAULT_BODY,
    SCORE_MAX_BODY,
    SCORE_PER_ATTRIBUTE,
    SCORE_REDUCE_DAY,
)
from src.core.constants.exercise_area_constants import (
    EXERCISE_AREAS,
    LEVEL_HIGHEST,
    LEVEL_MIDDLE,
    LEVEL_SUB,
    get_all_child,
)
from src.core.constants.protocol_constants import PROTOCOL_TYPE
from src.core.constants.step_core_constants import WALKING_TYPES
from src.core.enums.enums import (
    BloodPressureStatus,
    BloodSugarStatus,
    BloodSugarType,
    BMIStatus,
    BodyPartType,
    HealthHistoryType,
    ProtocolStatus,
    RegionClassification,
    WorkoutAttribute,
)
from src.core.exception.application_exceptions import NotFoundException
from src.core.models.models import (
    HealthHistoryModel,
    RoutineActivityModel,
    UserBodyScore,
    UserModel,
    UserStepModel,
    UserTenantModel,
    UserTreatmentModel,
    WorkoutActivityModel,
    WorkoutModel,
)


def get_radar_data(
    start_date: date, end_date: date, user: CurrentUser, db: Session, member: MemberInfoHistory | None
) -> List[RadarData]:
    user_id, tenant_id = extract_user_identity(user, member)

    attribute_score_step = get_attribute_scores_from_steps(start_date, end_date, user_id, tenant_id, db)

    workout_activities = (
        db.execute(
            select(WorkoutActivityModel).where(
                WorkoutActivityModel.user_id == user_id,
                WorkoutActivityModel.tenant_id == tenant_id,
                WorkoutActivityModel.is_done.is_(True),
                WorkoutActivityModel.performances.is_not(None),
                WorkoutActivityModel.performances != "",
                WorkoutActivityModel.created_at >= start_date,
                WorkoutActivityModel.created_at < end_date + timedelta(days=1),
            )
        )
        .scalars()
        .all()
    )

    routine_ids = [activity.routine_id for activity in workout_activities if activity.routine_id]

    routines_map = {}
    if routine_ids:
        routines = db.execute(select(RoutineActivityModel).where(RoutineActivityModel.uuid.in_(routine_ids))).scalars().all()
        routines_map = {routine.uuid: routine for routine in routines}

    attribute_score_workout = {}

    for item in workout_activities:
        performances = parse_json_list(item.performances, PerformanceWorkoutItem)

        if item.routine_id and item.routine_id in routines_map:
            # Routine Workout
            routine = routines_map[item.routine_id]
            update_attribute_scores(routine.performances, SCORE_PER_ATTRIBUTE, attribute_score_workout)

            for performance in performances:
                workout_attributes = get_performance_attributes(performance)
                update_attribute_scores(workout_attributes, SCORE_PER_ATTRIBUTE, attribute_score_workout)
        else:
            # Workout Body Part
            for performance in performances:
                workout_attributes = get_performance_attributes(performance)
                update_attribute_scores(workout_attributes, SCORE_PER_ATTRIBUTE, attribute_score_workout)

    # Combine step scores with workout scores
    combined_scores = combine_attribute_scores(attribute_score_workout, attribute_score_step)

    attribute_names = [attr.value for attr in WorkoutAttribute]

    if not combined_scores:
        return [
            RadarData(name=name, name_en=get_name_from_workout_attribute(name), score=0, workout_count=0)
            for name in attribute_names
        ]

    max_count = max(combined_scores.values())

    radars_data = []
    for name, combined_count in combined_scores.items():
        score = int(combined_count / max_count * 100) if max_count > 0 else 0
        radars_data.append(
            RadarData(name=name, name_en=get_name_from_workout_attribute(name), score=score, workout_count=combined_count)
        )

    existing_names = {item.name for item in radars_data}
    for name in set(attribute_names) - existing_names:
        radars_data.append(RadarData(name=name, name_en=get_name_from_workout_attribute(name), score=0, workout_count=0))

    radars_data.sort(key=lambda x: attribute_names.index(x.name))
    return radars_data


def update_attribute_scores(attributes: List[str], score_per_attr: float, attribute_scores: dict):
    for attr in attributes:
        enum_name = get_name_from_workout_attribute(attr)
        if enum_name:
            attribute_scores[enum_name] = attribute_scores.get(enum_name, 0) + score_per_attr


def get_name_from_workout_attribute(value: str) -> Optional[str]:
    for attr in WorkoutAttribute:
        if attr.value == value:
            return attr.name
    return ""


def get_performance_attributes(performance: PerformanceWorkoutItem) -> List[str]:
    return [performance.name] if performance.name != "" else []


def combine_attribute_scores(attribute_score_workout, attribute_score_step):
    combined_scores = {}
    for attr_name, score in attribute_score_step.items():
        calculate_combined_score(attr_name, score, combined_scores)

    for attr_name, score in attribute_score_workout.items():
        calculate_combined_score(attr_name, score, combined_scores)
    return combined_scores


def calculate_combined_score(attr_enum_name: str, score: float, combined_scores) -> None:
    try:
        name = WorkoutAttribute[attr_enum_name].value
        combined_scores[name] = round(combined_scores.get(name, 0) + score, 1)
    except (KeyError, AttributeError):
        pass


def get_workout_time_chart(
    start_date: date, end_date: date, user: CurrentUser, db: Session, member: MemberInfoHistory | None
) -> WorkoutTimeChartData:
    user_id, tenant_id = extract_user_identity(user, member)

    my_user_tenant_model = db.execute(
        select(UserTenantModel).where(UserTenantModel.user_id == user_id, UserTenantModel.tenant_id == tenant_id)
    ).scalar_one_or_none()

    if not my_user_tenant_model:
        raise NotFoundException(USER_NOT_FOUND)

    if not my_user_tenant_model.user.user_id_recommendation:
        return WorkoutTimeChartData(
            my_average=0,
            normal_group_average=0,
        )

    # My Average
    my_avg = average_workout_time(db, [user_id], tenant_id, start_date, end_date)

    treatment_models = (
        db.execute(
            select(UserTreatmentModel).where(
                UserTreatmentModel.tenant_id == tenant_id,
                UserTreatmentModel.user_id == user_id,
                UserTreatmentModel.treatment_uuid.is_not(None),
            )
        )
        .scalars()
        .all()
    )
    treatment_user_ids = set([treatment.user_id for treatment in treatment_models])

    user_models = (
        db.execute(
            select(UserTenantModel).where(
                UserTenantModel.tenant_id == tenant_id,
                UserTenantModel.user_id != user_id,
                UserTenantModel.role_id == (member.role if member else user.role.id),
                UserTenantModel.height.is_not(None),
                UserTenantModel.weight.is_not(None),
            )
        )
        .scalars()
        .all()
    )

    # Normal Group Average
    normal_user_ids = []
    for item in user_models:
        if get_bmi_status(item.weight, item.height) == BMIStatus.NORMAL and item.user_id not in treatment_user_ids:
            normal_user_ids.append(item.user_id)

    normal_avg = average_workout_time(db, normal_user_ids, tenant_id, start_date, end_date)

    # Rehab Group Average
    rehab_avg: Optional[int] = None
    my_treatments = list(filter(lambda treatment: treatment.user_id == user_id, treatment_models))

    if my_treatments:
        same_treatment_ids = get_same_treatment_ids(db, user_id, tenant_id, my_treatments)
        user_tenant_same_treatment_models = (
            db.execute(
                select(UserTenantModel).where(
                    UserTenantModel.tenant_id == tenant_id,
                    UserTenantModel.user_id.in_(same_treatment_ids),
                    UserTenantModel.height.is_not(None),
                    UserTenantModel.weight.is_not(None),
                )
            )
            .scalars()
            .all()
        )

        if user_tenant_same_treatment_models:
            rehab_user_ids = [item.user_id for item in user_tenant_same_treatment_models]
            rehab_avg = average_workout_time(db, rehab_user_ids, tenant_id, start_date, end_date)

    return WorkoutTimeChartData(my_average=my_avg, normal_group_average=normal_avg, rehab_group_average=rehab_avg)


def average_workout_time(db: Session, user_ids: List[str], tenant_id: str, start_date: date, end_date: date) -> int:
    data = db.execute(
        select(
            WorkoutActivityModel.user_id,
            cast(WorkoutActivityModel.created_at, Date).label("day"),
            func.sum(WorkoutActivityModel.progress_duration).label("total_duration"),
        )
        .where(
            WorkoutActivityModel.user_id.in_(user_ids),
            WorkoutActivityModel.tenant_id == tenant_id,
            WorkoutActivityModel.is_done.is_(True),
            WorkoutActivityModel.progress_duration.is_not(None),
            WorkoutActivityModel.created_at >= start_date,
            WorkoutActivityModel.created_at < end_date + timedelta(days=1),
        )
        .group_by(WorkoutActivityModel.user_id, cast(WorkoutActivityModel.created_at, Date))
    ).all()

    # initialize per-user buckets
    user_days = {uid: [] for uid in user_ids}
    for user_id, day, total_duration in data:
        user_days[user_id].append(total_duration)

    # compute per-user averages
    user_averages = []
    for uid in user_ids:
        durations = user_days.get(uid, [])
        if durations:
            user_avg = sum(durations) / len(durations)
            user_averages.append(user_avg)

    if not user_averages:
        return 0

    # group average of user averages
    group_avg = sum(user_averages) / len(user_averages)
    minutes = round(group_avg / (1000 * 60))
    return int(minutes)


def get_same_treatment_ids(db: Session, user_id: str, tenant_id: str, my_treatments):
    my_treatment_uuids = [item.treatment_uuid for item in my_treatments]
    len_uuids = len(my_treatment_uuids)
    data = (
        db.execute(
            select(UserTreatmentModel.user_id)
            .where(
                UserTreatmentModel.tenant_id == tenant_id,
                UserTreatmentModel.treatment_uuid.in_(my_treatment_uuids),
            )
            .group_by(UserTreatmentModel.user_id)
            .having(
                and_(
                    # Count of uuid matches number of my treatments
                    func.count(distinct(UserTreatmentModel.treatment_uuid)) == len_uuids,
                    # Ensure user has all my treatments
                    func.count(
                        distinct(
                            case(
                                (
                                    UserTreatmentModel.treatment_uuid.in_(my_treatment_uuids),
                                    UserTreatmentModel.treatment_uuid,
                                )
                            )
                        )
                    )
                    == len_uuids,
                )
            )
        )
        .scalars()
        .all()
    )
    return data


def get_recovery_chart(user: CurrentUser, db: Session, member: MemberInfoHistory | None):
    user_id, tenant_id = extract_user_identity(user, member)

    treatment_model = db.execute(
        select(UserTreatmentModel).where(
            UserTreatmentModel.tenant_id == tenant_id,
            UserTreatmentModel.user_id == user_id,
            UserTreatmentModel.treatment_uuid == PROTOCOL_TYPE["TKRA"]["treatment_id"],
        )
    ).scalar_one_or_none()

    if not treatment_model:
        return None

    if not treatment_model.applied_at:
        return None

    current_date = datetime.now(timezone.utc).date()
    occurrence_date = treatment_model.occurrence_date
    treatment_start_date = treatment_model.applied_at

    days_since_surgery = max(0, (current_date - occurrence_date).days)
    protocol_duration = PROTOCOL_TYPE["TKRA"]["duration_days"]

    protocol_status = calculate_protocol_status(treatment_model)
    if protocol_status != ProtocolStatus.IN_PROGRESS.name:
        return None

    workout_days = (
        db.execute(
            select(func.count(func.distinct(func.date(WorkoutModel.created_at)))).where(
                WorkoutModel.user_id == user_id,
                WorkoutModel.tenant_id == tenant_id,
                WorkoutModel.is_done.is_(True),
                WorkoutModel.created_at >= treatment_start_date,
            )
        ).scalar()
        or 0
    )

    recovery_rate_per_day = 100 / protocol_duration
    recovery_workout_days = recovery_rate_per_day * workout_days if workout_days > 0 else 0
    recovery_natural = recovery_rate_per_day * days_since_surgery
    recovery_rate = min(100, round(recovery_workout_days + recovery_natural))

    return RecoveryChartData(
        surgery_name=treatment_model.treatment_name,
        surgery_date=occurrence_date,
        days_since_surgery=days_since_surgery,
        protocol_duration_days=protocol_duration,
        recovery_rate=recovery_rate,
    )


def get_step_record_chart(user: CurrentUser, db: Session, member: MemberInfoHistory | None) -> List[StepRecordChartData]:
    user_id, tenant_id = extract_user_identity(user, member)

    current_date = datetime.now(timezone.utc).date()
    user_steps = db.execute(
        select(
            func.extract("hour", UserStepModel.start_at).label("hour"), func.sum(UserStepModel.step_count).label("total_steps")
        )
        .where(
            UserStepModel.user_id == user_id,
            UserStepModel.tenant_id == tenant_id,
            UserStepModel.step_count.is_not(None),
            UserStepModel.start_at >= current_date,
            UserStepModel.start_at < current_date + timedelta(days=1),
        )
        .group_by(func.extract("hour", UserStepModel.start_at))
        .order_by("hour")
    ).all()

    steps_by_hour = {int(hour): total_steps for hour, total_steps in user_steps}
    results = [
        StepRecordChartData(
            hour=datetime.combine(current_date, time(hour=hour)).isoformat() + "Z", total_steps=steps_by_hour.get(hour, 0)
        )
        for hour in range(24)
    ]
    return results


def get_bmi_chart(user: CurrentUser, db: Session, member: MemberInfoHistory | None) -> BMIChartData:
    user_id, tenant_id = extract_user_identity(user, member)

    current_data = get_current_health_history(db, user_id, tenant_id, HealthHistoryType.BMI)
    current_height = None
    current_weight = None
    current_bmi = None
    bmi_category = BMIStatus.NOT_ENTERED
    if current_data:
        current_height = current_data.metric_primary
        current_weight = current_data.metric_secondary
        current_bmi = calculate_bmi(current_weight, current_height)
        bmi_category = get_bmi_status(current_weight, current_height)

    months_config = generate_12_months()
    db_months = [month["db_format"] for month in months_config]

    chart_data = []
    all_month_data = get_health_history_by_months(db, user_id, tenant_id, db_months, HealthHistoryType.BMI)
    for month_config in months_config:
        db_month = month_config["db_format"]
        chart_month = month_config["chart_format"]

        monthly_data: HealthHistoryModel = next(
            filter(lambda item: item.month == db_month, all_month_data), HealthHistoryModel(metric_primary=0, metric_secondary=0)
        )

        chart_data.append(BMIMonthly(month=chart_month, height=monthly_data.metric_primary, weight=monthly_data.metric_secondary))

    return BMIChartData(
        current_bmi=current_bmi,
        current_height=current_height,
        current_weight=current_weight,
        bmi_category=bmi_category,
        chart_data=chart_data,
    )


def get_current_health_history(db: Session, user_id: str, tenant_id: str, health_type: HealthHistoryType) -> HealthHistoryModel:
    return db.execute(
        select(HealthHistoryModel)
        .where(
            HealthHistoryModel.user_id == user_id,
            HealthHistoryModel.tenant_id == tenant_id,
            HealthHistoryModel.type == health_type.value,
        )
        .order_by(desc(HealthHistoryModel.month), desc(HealthHistoryModel.created_at))
        .limit(1)
    ).scalar_one_or_none()


def get_health_history_by_months(
    db: Session, user_id: str, tenant_id: str, months: List[str], health_type: HealthHistoryType
) -> List[HealthHistoryModel]:
    health_history_models = list(
        db.execute(
            select(HealthHistoryModel)
            .where(
                HealthHistoryModel.user_id == user_id,
                HealthHistoryModel.tenant_id == tenant_id,
                HealthHistoryModel.type == health_type.value,
                HealthHistoryModel.month.in_(months),
            )
            .distinct(HealthHistoryModel.month)
            .order_by(HealthHistoryModel.month, desc(HealthHistoryModel.created_at))
        )
        .scalars()
        .all()
    )

    january_current_year = f"{datetime.now(timezone.utc).year}-01"

    january_data = next(filter(lambda item: item.month == january_current_year, health_history_models), None)

    if january_data is None:
        previous_year_data = db.execute(
            select(HealthHistoryModel)
            .where(
                HealthHistoryModel.user_id == user_id,
                HealthHistoryModel.tenant_id == tenant_id,
                HealthHistoryModel.type == health_type.value,
                HealthHistoryModel.month < january_current_year,
            )
            .order_by(desc(HealthHistoryModel.month), desc(HealthHistoryModel.created_at))
            .limit(1)
        ).scalar_one_or_none()

        if previous_year_data:
            january_replacement = HealthHistoryModel(
                user_id=previous_year_data.user_id,
                tenant_id=previous_year_data.tenant_id,
                type=previous_year_data.type,
                month=january_current_year,
                metric_primary=previous_year_data.metric_primary,
                metric_secondary=previous_year_data.metric_secondary,
            )
            health_history_models.append(january_replacement)

    return health_history_models


def update_blood_sugar(request: BloodSugarItem, user: CurrentUser, db: Session):
    if not request.after_meal and not request.fasting:
        raise NotFoundException(AT_LEAST_ONE_BLOOD_SUGAR_MEASUREMENT_REQUIRED)

    current_time = datetime.now(timezone.utc)
    new_record = HealthHistoryModel(
        user_id=user.user_id,
        tenant_id=user.tenant.id,
        metric_primary=request.after_meal,
        metric_secondary=request.fasting,
        type=HealthHistoryType.BLOOD_SUGAR,
        month=current_time.strftime("%Y-%m"),
        created_at=current_time,
        updated_at=current_time,
    )
    db.add(new_record)
    db.commit()


def get_blood_sugar_chart(user: CurrentUser, db: Session, member: MemberInfoHistory | None) -> BloodSugarChartData:
    user_id, tenant_id = extract_user_identity(user, member)

    current_data = get_current_health_history(db, user_id, tenant_id, HealthHistoryType.BLOOD_SUGAR)
    current_blood_sugar = None
    current_after_meal = None
    current_fasting = None
    blood_sugar_category = BloodSugarStatus.NOT_ENTERED
    if current_data:
        current_after_meal = (
            current_data.metric_primary if current_data.metric_primary and current_data.metric_primary > 0 else None
        )
        current_fasting = (
            current_data.metric_secondary if current_data.metric_secondary and current_data.metric_secondary > 0 else None
        )

        if current_after_meal is None and current_fasting is not None:
            current_blood_sugar = current_fasting
            blood_sugar_category = get_blood_sugar_status(current_blood_sugar, BloodSugarType.FASTING)
        elif current_fasting is None and current_after_meal is not None:
            current_blood_sugar = current_after_meal
            blood_sugar_category = get_blood_sugar_status(current_blood_sugar, BloodSugarType.AFTER_MEAL)
        elif current_after_meal is not None and current_fasting is not None:
            after_meal_status = get_blood_sugar_status(current_after_meal, BloodSugarType.AFTER_MEAL)
            fasting_status = get_blood_sugar_status(current_fasting, BloodSugarType.FASTING)

            priority_order = [
                BloodSugarStatus.NORMAL,
                BloodSugarStatus.HYPOGLYCEMIA,
                BloodSugarStatus.CAUTION,
                BloodSugarStatus.DIABETES_RISK,
                BloodSugarStatus.DIABETES,
            ]
            if priority_order.index(after_meal_status) >= priority_order.index(fasting_status):
                current_blood_sugar = current_after_meal
                blood_sugar_category = after_meal_status
            else:
                current_blood_sugar = current_fasting
                blood_sugar_category = fasting_status

    months_config = generate_12_months()
    db_months = [month["db_format"] for month in months_config]
    chart_data = []
    all_month_data = get_health_history_by_months(db, user_id, tenant_id, db_months, HealthHistoryType.BLOOD_SUGAR)
    for month_config in months_config:
        db_month = month_config["db_format"]
        chart_month = month_config["chart_format"]

        monthly_data: HealthHistoryModel = next(
            filter(lambda item: item.month == db_month, all_month_data), HealthHistoryModel(metric_primary=0, metric_secondary=0)
        )
        after_meal_value = monthly_data.metric_primary if monthly_data.metric_primary is not None else 0
        fasting_value = monthly_data.metric_secondary if monthly_data.metric_secondary is not None else 0

        chart_data.append(
            BloodSugarMonthly(
                month=chart_month,
                after_meal=after_meal_value,
                fasting=fasting_value,
            )
        )

    return BloodSugarChartData(
        current_blood_sugar=current_blood_sugar or 0,
        current_after_meal=current_after_meal or 0,
        current_fasting=current_fasting or 0,
        blood_sugar_category=blood_sugar_category,
        chart_data=chart_data,
    )


def update_blood_pressure(request: BloodPressureItem, user: CurrentUser, db: Session):
    current_time = datetime.now(timezone.utc)
    new_record = HealthHistoryModel(
        user_id=user.user_id,
        tenant_id=user.tenant.id,
        metric_primary=request.systolic,
        metric_secondary=request.diastolic,
        type=HealthHistoryType.BLOOD_PRESSURE,
        month=current_time.strftime("%Y-%m"),
        created_at=current_time,
        updated_at=current_time,
    )
    db.add(new_record)
    db.commit()


def get_blood_pressure_chart(user: CurrentUser, db: Session, member: MemberInfoHistory | None) -> BloodPressureChartData:
    user_id, tenant_id = extract_user_identity(user, member)

    current_data = get_current_health_history(db, user_id, tenant_id, HealthHistoryType.BLOOD_PRESSURE)
    current_systolic = None
    current_diastolic = None
    blood_pressure_category = BloodPressureStatus.NOT_ENTERED
    if current_data:
        current_systolic = current_data.metric_primary
        current_diastolic = current_data.metric_secondary
        blood_pressure_category = get_blood_pressure_status(current_systolic, current_diastolic)

    months_config = generate_12_months()
    db_months = [month["db_format"] for month in months_config]
    chart_data = []
    all_month_data = get_health_history_by_months(db, user_id, tenant_id, db_months, HealthHistoryType.BLOOD_PRESSURE)
    for month_config in months_config:
        db_month = month_config["db_format"]
        chart_month = month_config["chart_format"]

        monthly_data: HealthHistoryModel = next(
            filter(lambda item: item.month == db_month, all_month_data), HealthHistoryModel(metric_primary=0, metric_secondary=0)
        )

        chart_data.append(
            BloodPressureMonthly(
                month=chart_month,
                systolic=int(monthly_data.metric_primary),
                diastolic=int(monthly_data.metric_secondary),
            )
        )

    return BloodPressureChartData(
        current_systolic=current_systolic or 0,
        current_diastolic=current_diastolic or 0,
        blood_pressure_category=blood_pressure_category,
        chart_data=chart_data,
    )


def get_body_score(user: CurrentUser, db: Session, member: MemberInfoHistory | None) -> BodyScoreData:
    current_time = datetime.now(timezone.utc)
    current_date = current_time.date()
    user_id, tenant_id = extract_user_identity(user, member)

    step_body_part_scores = get_body_part_scores_from_steps(user_id, tenant_id, current_time, db)

    default_body_part_scores = get_default_body_part_score(user_id, tenant_id, current_time, db)
    today_body_part_scores = get_today_body_part_scores(user_id, tenant_id, current_date, step_body_part_scores, db)
    previous_body_part_scores = get_previous_body_part_score(user_id, tenant_id, current_date, db)
    total_body_part_score = combine_body_part_score_attributes(
        default_body_part_scores, today_body_part_scores, previous_body_part_scores
    )

    body_part_scores_final = []
    for body_part_type, score, attributes in total_body_part_score:
        body_part_value = BodyPartType[body_part_type].value if hasattr(BodyPartType, body_part_type) else ""
        region, parent_region = get_region_info(body_part_type)
        region_classification = get_region_classification(body_part_type)
        weak_attributes_list = [WorkoutAttribute[attr].value for attr in attributes] if isinstance(attributes, list) else []

        body_part_score = BodyPartScore(
            type=body_part_type,
            name=body_part_value,
            score=score,
            region=region,
            parent_region=parent_region,
            region_classification=region_classification,
            attributes=weak_attributes_list,
        )
        body_part_scores_final.append(body_part_score)

    total_score = 0
    count_fields = 0
    for body_part_score in body_part_scores_final:
        total_score += body_part_score.score
        count_fields += 1

    total_health_balance = round(total_score / count_fields, 1) if count_fields > 0 else 0

    return BodyScoreData(
        current_at=current_time,
        total_health_balance=total_health_balance,
        body_parts=body_part_scores_final,
    )


def combine_body_part_score_attributes(default_body_part_scores, today_body_part_scores, previous_body_part_scores):
    body_part_scores: List[Tuple[str, float, List[str]]] = []
    for body_part in BodyPartType:
        body_part_name = body_part.name

        # Get today and previous scores with attributes
        default_record = next((item for item in default_body_part_scores if item[0] == body_part_name), None)
        today_record = next((item for item in today_body_part_scores if item[0] == body_part_name), None)
        previous_record = next((item for item in previous_body_part_scores if item[0] == body_part_name), None)

        default_score = default_record[1] if default_record else 0.0
        today_score = today_record[1] if today_record else 0.0
        previous_score = previous_record[1] if previous_record else 0.0
        final_score = min(SCORE_MAX_BODY, round(default_score + today_score + previous_score, 1))

        # Parse attributes from both records
        today_attrs = parse_attributes_from_record(today_record[2] if today_record else None)
        previous_attrs = parse_attributes_from_record(previous_record[2] if previous_record else None)

        combined_attrs = {}
        all_keys = set(today_attrs.keys()) | set(previous_attrs.keys())
        for key in all_keys:
            combined_attrs[key] = today_attrs.get(key, 0) + previous_attrs.get(key, 0)

        all_workout_attrs = {attr.name for attr in WorkoutAttribute}

        if combined_attrs:
            missing_attrs = all_workout_attrs - set(combined_attrs.keys())

            if missing_attrs:
                weak_attributes = list(missing_attrs)
            else:
                min_value = min(combined_attrs.values())
                weak_attributes = [attr for attr, value in combined_attrs.items() if value == min_value]
        else:
            weak_attributes = list(all_workout_attrs)

        body_part_scores.append((body_part_name, final_score, weak_attributes))
    return body_part_scores


def get_default_body_part_score(
    user_id: str, tenant_id: str, current_time: datetime, db: Session
) -> List[Tuple[str, float, str]]:
    default_body_part_scores: List[Tuple[str, float, str]] = []

    user = db.execute(
        select(UserModel)
        .join(UserTenantModel)
        .where(
            UserTenantModel.user_id == user_id,
            UserTenantModel.tenant_id == tenant_id,
        )
    ).scalar_one_or_none()

    if not user:
        return default_body_part_scores

    early_records = db.execute(
        select(UserBodyScore.type, UserBodyScore.start_date)
        .where(
            UserBodyScore.user_id == user_id,
            UserBodyScore.tenant_id == tenant_id,
        )
        .distinct(UserBodyScore.type)
        .order_by(UserBodyScore.type, UserBodyScore.start_date.asc())
    ).all()

    early_record_map = {record.type: record.start_date for record in early_records}

    current_date = current_time.date()

    for body_part in BodyPartType:
        body_part_name = body_part.name

        reference_date = early_record_map.get(body_part_name)

        if reference_date:
            days_since_update = (reference_date - user.created_at.date()).days
        else:
            days_since_update = (current_date - user.created_at.date()).days

        reduced_score = max(0.0, round(SCORE_DEFAULT_BODY - (days_since_update * SCORE_REDUCE_DAY), 1))
        default_body_part_scores.append((body_part_name, reduced_score, ""))

    return default_body_part_scores


def get_today_body_part_scores(
    user_id: str, tenant_id: str, current_date: date, body_part_score_steps: dict, db: Session
) -> List[Tuple[str, float, str]]:
    today_body_part_scores: List[Tuple[str, float, str]] = []

    body_part_name = [item.name for item in BodyPartType]
    today_score_records = (
        db.execute(
            select(UserBodyScore)
            .where(
                UserBodyScore.user_id == user_id,
                UserBodyScore.tenant_id == tenant_id,
                UserBodyScore.type.in_(body_part_name),
                UserBodyScore.start_date == current_date,
            )
            .order_by(UserBodyScore.start_date.desc())
        )
        .scalars()
        .all()
    )

    for body_part in BodyPartType:
        body_part_name = body_part.name

        record = next(filter(lambda r: r.type == body_part_name, today_score_records), None)
        if record:
            today_total_score = record.score
            current_day_step_score = body_part_score_steps.get(body_part_name, 0.0)
            total_score_today = min(MAX_DAILY_WORKOUT_SCORE, today_total_score + current_day_step_score)

            today_body_part_scores.append((body_part_name, total_score_today, record.attributes))
        else:
            today_body_part_scores.append((body_part_name, round(body_part_score_steps.get(body_part_name, 0.0), 1), ""))

    return today_body_part_scores


def get_previous_body_part_score(user_id: str, tenant_id: str, current_date: date, db: Session) -> List[Tuple[str, float, str]]:
    body_part_names = [body_part.name for body_part in BodyPartType]

    all_records = (
        db.execute(
            select(UserBodyScore)
            .where(
                UserBodyScore.user_id == user_id,
                UserBodyScore.tenant_id == tenant_id,
                UserBodyScore.type.in_(body_part_names),
                UserBodyScore.start_date < current_date,
            )
            .order_by(UserBodyScore.type, UserBodyScore.start_date.desc())
        )
        .scalars()
        .all()
    )

    records_by_type = {}
    for record in all_records:
        if record.type not in records_by_type:
            records_by_type[record.type] = []
        records_by_type[record.type].append(record)

    previous_body_part_scores = []
    for body_part in BodyPartType:
        body_part_name = body_part.name
        previous_records = records_by_type.get(body_part_name, [])

        total_score = 0.0
        combined_attributes = {}

        if previous_records:
            for record in previous_records:
                days_since_update = (current_date - record.start_date).days
                reduced_score = max(0.0, round(float(record.score) - (days_since_update * SCORE_REDUCE_DAY), 1))
                total_score += reduced_score

                attrs = parse_attributes_from_record(record.attributes)
                for key, value in attrs.items():
                    combined_attributes[key] = combined_attributes.get(key, 0) + value

            attr_str = str([combined_attributes]) if combined_attributes else ""
            previous_body_part_scores.append((body_part_name, round(total_score, 1), attr_str))
        else:
            previous_body_part_scores.append((body_part_name, 0.0, ""))

    return previous_body_part_scores


def get_region_info(body_part_type: str) -> tuple[str, str]:
    area = EXERCISE_AREAS[body_part_type]
    area_level = area.level

    if area_level == LEVEL_SUB and area.parent:
        parent_area = EXERCISE_AREAS.get(area.parent)
        if parent_area:
            return parent_area.name_kr, parent_area.name_kr

    if area_level == LEVEL_MIDDLE and area.parent:
        parent_area = EXERCISE_AREAS.get(area.parent)
        if parent_area:
            return area.name_kr, parent_area.name_kr

    if area_level == LEVEL_HIGHEST:
        return area.name_kr, area.name_kr

    return "", ""


def get_region_classification(body_part_type: str) -> str:
    area = EXERCISE_AREAS[body_part_type]
    classification = area.classification
    if classification:
        try:
            return RegionClassification[classification].value
        except (KeyError, ValueError):
            return ""

    return ""


def extract_user_identity(current_user: CurrentUser, member: MemberInfoHistory | None) -> tuple[str, str]:
    user_id = member.id if member is not None else current_user.user_id
    tenant_id = member.belong_id if member is not None else current_user.tenant.id
    return user_id, tenant_id


def get_body_part_scores_from_steps(user_id: str, tenant_id: str, current_time: datetime, db: Session):
    avg_step = get_avg_step_count(datetime.combine(current_time, time.min), current_time, user_id, tenant_id, db)
    step_count = (avg_step[0] or 0) if avg_step else 0
    duration_minutes = (avg_step[1] or 0) if avg_step else 0

    body_part_score = {}
    if duration_minutes > 0:
        steps_per_minute = step_count / duration_minutes

        walking_type = None
        for w_type, params in WALKING_TYPES.items():
            if params["steps_per_minute"][0] <= steps_per_minute < params["steps_per_minute"][1]:
                walking_type = w_type
                break

        if walking_type:
            for category in WALKING_TYPES[walking_type]["categories"]:
                if category["range"][0] <= step_count <= category["range"][1]:
                    for region, points in category["points"].items():
                        child_body_parts = get_all_child(region)
                        for body_part in child_body_parts:
                            body_part_score[body_part] = max(
                                body_part_score.get(body_part, 0), min(MAX_DAILY_WORKOUT_SCORE, points)
                            )
                    break

    return body_part_score


def get_attribute_scores_from_steps(start_date: date, end_date: date, user_id: str, tenant_id: str, db: Session):

    avg_step = get_avg_step_count(
        datetime.combine(start_date, time.min), datetime.combine(end_date, time.max), user_id, tenant_id, db
    )
    step_count = (avg_step[0] or 0) if avg_step else 0
    duration_minutes = (avg_step[1] or 0) if avg_step else 0

    all_workout_attrs = {attr.name for attr in WorkoutAttribute}
    attribute_scores = {}

    if duration_minutes > 0:
        steps_per_minute = step_count / duration_minutes

        walking_type = None
        for w_type, params in WALKING_TYPES.items():
            if params["steps_per_minute"][0] <= steps_per_minute < params["steps_per_minute"][1]:
                walking_type = w_type
                break

        if walking_type:
            for category in WALKING_TYPES[walking_type]["categories"]:
                if category["range"][0] <= step_count <= category["range"][1]:
                    for attribute, point in category["points"].items():
                        if attribute not in all_workout_attrs:
                            continue
                        attribute_scores[attribute] = point + attribute_scores.get(attribute, 0)
                    break

    return attribute_scores
