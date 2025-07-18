from collections import Counter
from datetime import date, datetime, time, timedelta, timezone
from typing import List, Optional

from sqlalchemy import Date, and_, case, cast, desc, distinct, func, select
from sqlalchemy.orm import Session

from src.api.auth.schemas.auth_schemas import CurrentUser
from src.api.v1.history.services import parse_json_list
from src.api.v1.summary.schemas.summary_schema import (
    BloodPressureChartData,
    BloodPressureItem,
    BloodPressureMonthly,
    BloodSugarChartData,
    BloodSugarItem,
    BloodSugarMonthly,
    BMIChartData,
    BMIMonthly,
    RadarData,
    RecoveryChartData,
    StepRecordChartData,
    WorkoutTimeChartData,
)
from src.api.v1.summary.services import (
    CORE_ATTRIBUTE_NAMES,
    TKRA_PROTOCOL,
    calculate_bmi,
    generate_12_months,
    get_blood_pressure_status,
    get_blood_sugar_status,
    get_bmi_status,
)
from src.api.v1.workout.schemas.routine_schema import PerformanceWorkoutItem
from src.core.commons.error_message_commons import (
    AT_LEAST_ONE_BLOOD_SUGAR_MEASUREMENT_REQUIRED,
    MISSING_SENT_BASIC_INFO,
    USER_NOT_FOUND,
)
from src.core.enums.enums import (
    BloodPressureStatus,
    BloodSugarStatus,
    BloodSugarType,
    BMIStatus,
    HealthHistoryType,
)
from src.core.exception.application_exceptions import NotFoundException
from src.core.models.models import (
    HealthHistoryModel,
    UserStepModel,
    UserTenantModel,
    UserTreatmentModel,
    WorkoutModel,
)


def get_radar_data(start_date: date, end_date: date, user: CurrentUser, db: Session) -> List[RadarData]:

    performances = (
        db.execute(
            select(WorkoutModel.performances).where(
                WorkoutModel.user_id == user.user_id,
                WorkoutModel.tenant_id == user.tenant.id,
                WorkoutModel.is_done.is_(True),
                WorkoutModel.performances.is_not(None),
                WorkoutModel.performances != "",
                WorkoutModel.updated_at >= start_date,
                WorkoutModel.updated_at < end_date + timedelta(days=1),
            )
        )
        .scalars()
        .all()
    )

    flat_items: List[PerformanceWorkoutItem] = []

    for item in performances:
        flat_items.extend(parse_json_list(item, PerformanceWorkoutItem))

    radars_data: List[RadarData] = []
    if not flat_items:
        radars_data.extend(RadarData(name=name, score=0, workout_count=0) for name in CORE_ATTRIBUTE_NAMES)
        return radars_data

    id_counter = Counter()
    name_map: dict[str, str] = {}
    for item in flat_items:
        id_counter[item.id] += 1
        name_map[item.id] = item.name

    max_count = max(id_counter.values())

    for item_id, item_count in id_counter.items():
        score = int(item_count / max_count * 100) if max_count > 0 else 0
        radars_data.append(RadarData(name=name_map[item_id], score=score, workout_count=item_count))

    for name in list(set(CORE_ATTRIBUTE_NAMES).symmetric_difference(set(name_map.values()))):
        radars_data.append(RadarData(name=name, score=0, workout_count=0))

    radars_data.sort(key=lambda x: CORE_ATTRIBUTE_NAMES.index(x.name))
    return radars_data


def get_workout_time_chart(start_date: date, end_date: date, user: CurrentUser, db: Session) -> WorkoutTimeChartData:
    if user.user_uuid is None:
        raise NotFoundException(MISSING_SENT_BASIC_INFO)

    my_user_tenant_model = db.execute(
        select(UserTenantModel).where(UserTenantModel.user_id == user.user_id, UserTenantModel.tenant_id == user.tenant.id)
    ).scalar_one_or_none()

    if not my_user_tenant_model:
        raise NotFoundException(USER_NOT_FOUND)

    # My Average
    my_bmi_status = get_bmi_status(my_user_tenant_model.weight, my_user_tenant_model.height)
    my_avg = average_workout_time(db, [user.user_id], user.tenant.id, start_date, end_date)

    treatment_models = (
        db.execute(
            select(UserTreatmentModel).where(
                UserTreatmentModel.tenant_id == user.tenant.id, UserTreatmentModel.treatment_uuid.is_not(None)
            )
        )
        .scalars()
        .all()
    )
    treatment_user_ids = set([treatment.user_id for treatment in treatment_models])

    user_models = (
        db.execute(
            select(UserTenantModel).where(
                UserTenantModel.tenant_id == user.tenant.id,
                UserTenantModel.user_id != user.user_id,
                UserTenantModel.role_id == user.role.id,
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

    normal_avg = average_workout_time(db, normal_user_ids, user.tenant.id, start_date, end_date)

    # Rehab Group Average
    rehab_avg: Optional[int] = None
    my_treatments = list(filter(lambda treatment: treatment.user_id == user.user_id, treatment_models))

    if my_treatments:
        same_treatment_ids = get_same_treatment_ids(db, user, my_treatments)
        user_tenant_same_treatment_models = (
            db.execute(
                select(UserTenantModel).where(
                    UserTenantModel.tenant_id == user.tenant.id,
                    UserTenantModel.user_id.in_(same_treatment_ids),
                    UserTenantModel.height.is_not(None),
                    UserTenantModel.weight.is_not(None),
                )
            )
            .scalars()
            .all()
        )

        rehab_user_ids = []
        for item in user_tenant_same_treatment_models:
            if get_bmi_status(item.weight, item.height) == my_bmi_status:
                rehab_user_ids.append(item.user_id)

        if rehab_user_ids:
            rehab_avg = average_workout_time(db, rehab_user_ids, user.tenant.id, start_date, end_date)

    return WorkoutTimeChartData(my_average=my_avg, normal_group_average=normal_avg, rehab_group_average=rehab_avg)


def average_workout_time(db: Session, user_ids: List[str], tenant_id: str, start_date: date, end_date: date) -> int:
    data = db.execute(
        select(
            WorkoutModel.user_id,
            cast(WorkoutModel.updated_at, Date).label("day"),
            func.sum(WorkoutModel.progress_duration).label("total_duration"),
        )
        .where(
            WorkoutModel.user_id.in_(user_ids),
            WorkoutModel.tenant_id == tenant_id,
            WorkoutModel.is_done.is_(True),
            WorkoutModel.progress_duration.is_not(None),
            WorkoutModel.updated_at >= start_date,
            WorkoutModel.updated_at < end_date + timedelta(days=1),
        )
        .group_by(WorkoutModel.user_id, cast(WorkoutModel.updated_at, Date))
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
        else:
            user_averages.append(0)

    if not user_averages:
        return 0

    # group average of user averages
    group_avg = sum(user_averages) / len(user_averages)
    minutes = round(group_avg / (1000 * 60))
    return int(minutes)


def get_same_treatment_ids(db: Session, user, my_treatments):
    my_treatment_uuids = [item.treatment_uuid for item in my_treatments]
    len_uuids = len(my_treatment_uuids)
    data = (
        db.execute(
            select(UserTreatmentModel.user_id)
            .where(
                UserTreatmentModel.tenant_id == user.tenant.id,
                UserTreatmentModel.user_id != user.user_id,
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


def get_recovery_chart(user: CurrentUser, db: Session):
    treatment_model = db.execute(
        select(UserTreatmentModel).where(
            UserTreatmentModel.tenant_id == user.tenant.id,
            UserTreatmentModel.user_id == user.user_id,
            UserTreatmentModel.treatment_uuid == TKRA_PROTOCOL["treatment_id"],
        )
    ).scalar_one_or_none()

    if not treatment_model:
        return None

    occurrence_date = treatment_model.occurrence_date
    treatment_create_date = treatment_model.created_at.date()
    days_since_surgery = max(0, (treatment_create_date - occurrence_date).days)
    protocol_duration = TKRA_PROTOCOL["duration_days"]

    if days_since_surgery > protocol_duration:
        return RecoveryChartData(
            surgery_name=treatment_model.treatment_name,
            surgery_date=occurrence_date,
            days_since_surgery=days_since_surgery,
            protocol_duration_days=protocol_duration,
            recovery_rate=100,
        )

    workout_days = (
        db.execute(
            select(func.count(func.distinct(func.date(WorkoutModel.updated_at)))).where(
                WorkoutModel.user_id == user.user_id,
                WorkoutModel.tenant_id == user.tenant.id,
                WorkoutModel.is_done.is_(True),
                WorkoutModel.updated_at >= treatment_create_date,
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


def get_step_record_chart(user: CurrentUser, db: Session) -> List[StepRecordChartData]:
    current_date = datetime.now(timezone.utc).date()
    user_steps = db.execute(
        select(
            func.extract("hour", UserStepModel.start_at).label("hour"), func.sum(UserStepModel.step_count).label("total_steps")
        )
        .where(
            UserStepModel.user_id == user.user_id,
            UserStepModel.tenant_id == user.tenant.id,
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


def get_bmi_chart(user: CurrentUser, db: Session) -> BMIChartData:
    current_data = get_current_health_history(db, user.user_id, user.tenant.id, HealthHistoryType.BMI)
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
    all_month_data = get_health_history_by_months(db, user.user_id, user.tenant.id, db_months, HealthHistoryType.BMI)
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


def get_blood_sugar_chart(user: CurrentUser, db: Session) -> BloodSugarChartData:
    current_data = get_current_health_history(db, user.user_id, user.tenant.id, HealthHistoryType.BLOOD_SUGAR)
    current_blood_sugar = None
    current_after_meal = None
    current_fasting = None
    blood_sugar_category = BloodSugarStatus.NOT_ENTERED
    if current_data:
        current_after_meal = current_data.metric_primary
        current_fasting = current_data.metric_secondary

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
                BloodSugarStatus.HYPOGLYCEMIA,
                BloodSugarStatus.NORMAL,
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
    all_month_data = get_health_history_by_months(db, user.user_id, user.tenant.id, db_months, HealthHistoryType.BLOOD_SUGAR)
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
        current_blood_sugar=current_blood_sugar,
        current_after_meal=current_after_meal,
        current_fasting=current_fasting,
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


def get_blood_pressure_chart(user: CurrentUser, db: Session) -> BloodPressureChartData:
    current_data = get_current_health_history(db, user.user_id, user.tenant.id, HealthHistoryType.BLOOD_PRESSURE)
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
    all_month_data = get_health_history_by_months(db, user.user_id, user.tenant.id, db_months, HealthHistoryType.BLOOD_PRESSURE)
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
        current_systolic=current_systolic,
        current_diastolic=current_diastolic,
        blood_pressure_category=blood_pressure_category,
        chart_data=chart_data,
    )
