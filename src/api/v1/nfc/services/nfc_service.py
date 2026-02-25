import calendar
import uuid
from datetime import datetime, timedelta, timezone
from typing import List

from sqlalchemy import Date, cast, desc, extract, func, select, text
from sqlalchemy.orm import Session

from src.api.auth.schemas.auth_schemas import CurrentRole, CurrentTenant, CurrentUser
from src.api.v1.cms.service.member.schemas.member_history_schema import (
    MemberInfoHistory,
)
from src.api.v1.exercise.services import exercise_services
from src.api.v1.nfc.schemas.nfc_schema import (
    HourlyStepData,
    NfcRoomHistory,
    NfcRoomResponse,
    NfcSessionResponse,
    StepCountInfo,
    Top5Workout,
    WorkoutSummary,
)
from src.api.v1.summary.schemas.summary_schema import (
    BloodPressureChartData,
    BloodPressureMonthly,
    BloodSugarChartData,
    BloodSugarMonthly,
    BMIChartData,
    BMIMonthly,
)
from src.api.v1.summary.services import (
    calculate_bmi,
    get_blood_pressure_status,
    get_blood_sugar_status,
    get_bmi_status,
    summary_service,
)
from src.core.configs import settings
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
    NfcRoomInfoModel,
    TenantModel,
    UserModel,
    UserStepModel,
    UserTenantModel,
    UserTreatmentModel,
    WorkoutActivityModel,
)


def create_nfc_room(room_id: str, user_id: str, db: Session) -> NfcSessionResponse:
    current_time = datetime.now(timezone.utc)
    nfc_room = NfcRoomInfoModel(
        id=str(uuid.uuid4()),
        user_id=user_id,
        room_id=room_id,
        created_at=current_time,
        expires_at=current_time + timedelta(minutes=settings.NFC_ROOM_EXPIRE_MINUTES),
    )
    db.add(nfc_room)
    db.commit()
    db.refresh(nfc_room)

    return NfcSessionResponse(
        id=nfc_room.id,
        user_id=nfc_room.user_id,
        room_id=nfc_room.room_id,
        created_at=nfc_room.created_at,
        expires_at=nfc_room.expires_at,
        last_read_at=nfc_room.last_read_at,
    )


def get_nfc_session(room_id: str, db: Session) -> NfcSessionResponse:
    current_time = datetime.now(timezone.utc)

    nfc_room = db.execute(
        select(NfcRoomInfoModel)
        .where(
            NfcRoomInfoModel.room_id == room_id,
            NfcRoomInfoModel.expires_at.is_not(None),
            NfcRoomInfoModel.expires_at > current_time,
        )
        .order_by(NfcRoomInfoModel.created_at.desc())
        .limit(1)
    ).scalar_one_or_none()

    if not nfc_room:
        raise NotFoundException("NFC session not found")

    return NfcSessionResponse(
        id=nfc_room.id,
        user_id=nfc_room.user_id,
        room_id=nfc_room.room_id,
        created_at=nfc_room.created_at,
        expires_at=nfc_room.expires_at,
        last_read_at=nfc_room.last_read_at,
    )


def _generate_rolling_12_months() -> List[dict]:
    """현재 월부터 과거 12개월을 생성한다. (기존 generate_12_months()는 당해년도 1~12월)"""
    now = datetime.now(timezone.utc)
    months = []
    for i in range(11, -1, -1):
        # i=11 → 11개월 전, i=0 → 현재 월
        year = now.year
        month = now.month - i
        while month <= 0:
            month += 12
            year -= 1
        db_format = f"{year}-{month:02d}"
        chart_format = calendar.month_abbr[month]
        months.append({"db_format": db_format, "chart_format": chart_format})
    return months


def _get_rolling_health_history_by_months(
    db: Session, user_id: str, tenant_id: str, months: List[str], health_type: HealthHistoryType
) -> List[HealthHistoryModel]:
    """롤링 12개월에 대한 건강 이력을 조회한다. 첫 월에 데이터가 없으면 이전 데이터로 보정."""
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

    first_month = months[0]  # 가장 오래된 월
    first_month_data = next(filter(lambda item: item.month == first_month, health_history_models), None)

    if first_month_data is None:
        previous_data = db.execute(
            select(HealthHistoryModel)
            .where(
                HealthHistoryModel.user_id == user_id,
                HealthHistoryModel.tenant_id == tenant_id,
                HealthHistoryModel.type == health_type.value,
                HealthHistoryModel.month < first_month,
            )
            .order_by(desc(HealthHistoryModel.month), desc(HealthHistoryModel.created_at))
            .limit(1)
        ).scalar_one_or_none()

        if previous_data:
            replacement = HealthHistoryModel(
                user_id=previous_data.user_id,
                tenant_id=previous_data.tenant_id,
                type=previous_data.type,
                month=first_month,
                metric_primary=previous_data.metric_primary,
                metric_secondary=previous_data.metric_secondary,
            )
            health_history_models.append(replacement)

    return health_history_models


def _get_current_health_history(db: Session, user_id: str, tenant_id: str, health_type: HealthHistoryType):
    """가장 최신 건강 이력 한 건 조회."""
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


def get_nfc_bmi_chart(user_id: str, tenant_id: str, db: Session) -> BMIChartData:
    """NFC용 BMI 차트 — 현재부터 과거 12개월."""
    current_data = _get_current_health_history(db, user_id, tenant_id, HealthHistoryType.BMI)
    current_height = None
    current_weight = None
    current_bmi = None
    bmi_category = BMIStatus.NOT_ENTERED
    if current_data:
        current_height = current_data.metric_primary
        current_weight = current_data.metric_secondary
        current_bmi = calculate_bmi(current_weight, current_height)
        bmi_category = get_bmi_status(current_weight, current_height)

    months_config = _generate_rolling_12_months()
    db_months = [m["db_format"] for m in months_config]
    all_month_data = _get_rolling_health_history_by_months(db, user_id, tenant_id, db_months, HealthHistoryType.BMI)

    chart_data = []
    for mc in months_config:
        monthly_data = next(
            filter(lambda item, dm=mc["db_format"]: item.month == dm, all_month_data),
            HealthHistoryModel(metric_primary=0, metric_secondary=0),
        )
        chart_data.append(
            BMIMonthly(month=mc["chart_format"], height=monthly_data.metric_primary, weight=monthly_data.metric_secondary)
        )

    return BMIChartData(
        current_bmi=current_bmi,
        current_height=current_height,
        current_weight=current_weight,
        bmi_category=bmi_category,
        chart_data=chart_data,
    )


def get_nfc_blood_sugar_chart(user_id: str, tenant_id: str, db: Session) -> BloodSugarChartData:
    """NFC용 혈당 차트 — 현재부터 과거 12개월."""
    current_data = _get_current_health_history(db, user_id, tenant_id, HealthHistoryType.BLOOD_SUGAR)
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

    months_config = _generate_rolling_12_months()
    db_months = [m["db_format"] for m in months_config]
    all_month_data = _get_rolling_health_history_by_months(db, user_id, tenant_id, db_months, HealthHistoryType.BLOOD_SUGAR)

    chart_data = []
    for mc in months_config:
        monthly_data = next(
            filter(lambda item, dm=mc["db_format"]: item.month == dm, all_month_data),
            HealthHistoryModel(metric_primary=0, metric_secondary=0),
        )
        after_meal_value = monthly_data.metric_primary if monthly_data.metric_primary is not None else 0
        fasting_value = monthly_data.metric_secondary if monthly_data.metric_secondary is not None else 0
        chart_data.append(BloodSugarMonthly(month=mc["chart_format"], after_meal=after_meal_value, fasting=fasting_value))

    return BloodSugarChartData(
        current_blood_sugar=current_blood_sugar or 0,
        current_after_meal=current_after_meal or 0,
        current_fasting=current_fasting or 0,
        blood_sugar_category=blood_sugar_category,
        chart_data=chart_data,
    )


def get_nfc_blood_pressure_chart(user_id: str, tenant_id: str, db: Session) -> BloodPressureChartData:
    """NFC용 혈압 차트 — 현재부터 과거 12개월."""
    current_data = _get_current_health_history(db, user_id, tenant_id, HealthHistoryType.BLOOD_PRESSURE)
    current_systolic = None
    current_diastolic = None
    blood_pressure_category = BloodPressureStatus.NOT_ENTERED
    if current_data:
        current_systolic = current_data.metric_primary
        current_diastolic = current_data.metric_secondary
        blood_pressure_category = get_blood_pressure_status(current_systolic, current_diastolic)

    months_config = _generate_rolling_12_months()
    db_months = [m["db_format"] for m in months_config]
    all_month_data = _get_rolling_health_history_by_months(db, user_id, tenant_id, db_months, HealthHistoryType.BLOOD_PRESSURE)

    chart_data = []
    for mc in months_config:
        monthly_data = next(
            filter(lambda item, dm=mc["db_format"]: item.month == dm, all_month_data),
            HealthHistoryModel(metric_primary=0, metric_secondary=0),
        )
        chart_data.append(
            BloodPressureMonthly(
                month=mc["chart_format"],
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


def _build_patient_response(
    user_id: str, db: Session, expires_at: datetime = None, use_rolling_months: bool = False
) -> NfcRoomResponse:
    current_time = datetime.now(timezone.utc)

    user_tenant = db.execute(select(UserTenantModel).where(UserTenantModel.user_id == user_id)).scalar_one_or_none()

    if not user_tenant:
        raise NotFoundException("User tenant not found")

    tenant_id = user_tenant.tenant_id
    role_id = user_tenant.role_id

    tenant = db.execute(select(TenantModel).where(TenantModel.id == tenant_id)).scalar_one_or_none()
    tenant_name = tenant.name if tenant else ""

    fake_current_user = CurrentUser(
        user_id=user_id,
        phone="",
        role=CurrentRole(id=role_id, name=""),
        tenant=CurrentTenant(id=tenant_id, name=tenant_name),
    )

    member = MemberInfoHistory(id=user_id, belong_id=tenant_id)

    basic_info = exercise_services.get_basic_information(fake_current_user, db)

    if use_rolling_months:
        bmi = get_nfc_bmi_chart(user_id, tenant_id, db)
        blood_sugar = get_nfc_blood_sugar_chart(user_id, tenant_id, db)
        blood_pressure = get_nfc_blood_pressure_chart(user_id, tenant_id, db)
    else:
        bmi = summary_service.get_bmi_chart(fake_current_user, db, member)
        blood_sugar = summary_service.get_blood_sugar_chart(fake_current_user, db, member)
        blood_pressure = summary_service.get_blood_pressure_chart(fake_current_user, db, member)

    end_date = current_time.date()
    start_date = end_date - timedelta(days=6)
    radar_chart = summary_service.get_radar_data(start_date, end_date, fake_current_user, db, member)

    body_score = summary_service.get_body_score(fake_current_user, db, member)
    top5_workouts = get_top5_workouts(user_id, db)
    workout_summary = get_workout_summary(user_id, db)
    hourly_step_data = get_hourly_step_data(user_id, user_tenant.height or 0.0, user_tenant.gender or "", db)

    today_steps = sum(h.step_count for h in hourly_step_data)
    step_count_info = get_step_count_info(user_id, current_time, today_steps, db)

    return NfcRoomResponse(
        expires_at=expires_at,
        basic_info=basic_info,
        bmi=bmi,
        blood_sugar=blood_sugar,
        blood_pressure=blood_pressure,
        radar_chart=radar_chart,
        body_score=body_score,
        step_count_info=step_count_info,
        top5_workouts=top5_workouts,
        workout_summary=workout_summary,
        hourly_step_data=hourly_step_data,
    )


def get_nfc_room_data(session_id: str, db: Session) -> NfcRoomResponse:
    current_time = datetime.now(timezone.utc)

    nfc_room = db.execute(select(NfcRoomInfoModel).where(NfcRoomInfoModel.id == session_id)).scalar_one_or_none()

    if not nfc_room:
        raise NotFoundException("NFC session not found")

    if nfc_room.expires_at is None:
        raise NotFoundException("NFC session expired")

    expires_at = nfc_room.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at <= current_time:
        raise NotFoundException("NFC session expired")

    response = _build_patient_response(nfc_room.user_id, db, nfc_room.expires_at, use_rolling_months=True)

    # 조회 성공 → last_read_at 기록
    nfc_room.last_read_at = current_time
    db.commit()

    return response


def get_patient_data(user_id: str, db: Session) -> NfcRoomResponse:
    return _build_patient_response(user_id, db, use_rolling_months=True)


def get_step_count_info(user_id: str, current_time: datetime, today_steps: int, db: Session) -> StepCountInfo:
    # KST 기준 최근 7일 일평균 걸음수
    today = (current_time + timedelta(hours=9)).date()
    start_date = today - timedelta(days=6)

    daily_steps_subq = (
        select(
            cast(UserStepModel.start_at, Date).label("step_date"),
            func.sum(UserStepModel.step_count).label("daily_steps"),
        )
        .where(
            UserStepModel.user_id == user_id,
            cast(UserStepModel.start_at, Date) >= start_date,
        )
        .group_by(cast(UserStepModel.start_at, Date))
        .subquery()
    )

    avg_steps = db.execute(select(func.round(func.avg(daily_steps_subq.c.daily_steps)).label("avg_steps_7_days"))).scalar()

    return StepCountInfo(
        today=today_steps,
        average=int(avg_steps or 0),
    )


def get_top5_workouts(user_id: str, db: Session) -> list[Top5Workout]:
    query = text(
        """
        SELECT
            item->>'name' AS body_part,
            COUNT(*) AS count
        FROM workouts_activity,
             jsonb_array_elements(
               CASE
                 WHEN body_parts IS NULL OR body_parts = '' THEN '[]'::jsonb
                 ELSE body_parts::jsonb
               END
             ) AS item
        WHERE user_id = :user_id
          AND is_done = true
        GROUP BY body_part
        ORDER BY count DESC
        LIMIT 5
    """
    )

    rows = db.execute(query, {"user_id": user_id}).fetchall()
    return [Top5Workout(body_part=row.body_part, count=row.count) for row in rows]


def get_hourly_step_data(user_id: str, height: float, gender: str, db: Session) -> list[HourlyStepData]:
    # 보폭 계산 (cm → m): 남성 height×0.415, 여성 height×0.413
    if height <= 0:
        stride_m = 0.65
    elif gender.lower() in ("m", "male", "남", "남성"):
        stride_m = height * 0.415 / 100
    else:
        stride_m = height * 0.413 / 100

    # KST 오늘 기준 UTC 범위: 2026-02-13T15:00:00Z ~ 2026-02-14T15:00:00Z
    now_utc = datetime.now(timezone.utc)
    today_kst = (now_utc + timedelta(hours=9)).date()
    start_utc = datetime(today_kst.year, today_kst.month, today_kst.day, tzinfo=timezone.utc) - timedelta(hours=9)
    end_utc = start_utc + timedelta(days=1)

    # KST 시간대 기준 hour 추출 (UTC + 9시간)
    kst_hour = extract("hour", UserStepModel.start_at + timedelta(hours=9)).label("hour")

    rows = db.execute(
        select(
            kst_hour,
            func.sum(UserStepModel.step_count).label("step_count"),
            func.sum(extract("epoch", UserStepModel.end_at - UserStepModel.start_at)).label("walking_seconds"),
        )
        .where(
            UserStepModel.user_id == user_id,
            UserStepModel.start_at >= start_utc,
            UserStepModel.start_at <= end_utc,
        )
        .group_by(kst_hour)
        .order_by(kst_hour)
    ).all()

    hourly_map = {}
    for row in rows:
        h = int(row.hour)
        steps = int(row.step_count or 0)
        walking_seconds = float(row.walking_seconds or 0)
        distance_m = round(steps * stride_m)
        speed_kmh = round(distance_m * 3.6 / walking_seconds, 1) if walking_seconds > 0 else 0.0
        hourly_map[h] = HourlyStepData(
            hour=h,
            step_count=steps,
            distance_m=distance_m,
            speed_kmh=speed_kmh,
        )

    return [hourly_map.get(h, HourlyStepData(hour=h)) for h in range(24)]


def get_workout_summary(user_id: str, db: Session) -> WorkoutSummary:
    current_time = datetime.now(timezone.utc)

    # 전체 운동 통계 조회
    workout_stats = db.execute(
        select(
            func.count().label("total_count"),
            func.coalesce(func.sum(WorkoutActivityModel.progress_duration), 0).label("total_duration"),
            func.min(WorkoutActivityModel.created_at).label("first_workout_date"),
        ).where(
            WorkoutActivityModel.user_id == user_id,
            WorkoutActivityModel.is_done.is_(True),
        )
    ).one()

    total_count = workout_stats.total_count
    total_duration = int(workout_stats.total_duration)
    first_workout_date = workout_stats.first_workout_date

    # 일/주 평균 운동 계산 (duration: ms → 초, 반올림 정수)
    avg_count_per_day = 0
    avg_duration_per_day = 0
    avg_count_per_week = 0
    avg_duration_per_week = 0

    if first_workout_date and total_count > 0:
        if first_workout_date.tzinfo is None:
            first_workout_date = first_workout_date.replace(tzinfo=timezone.utc)
        total_days = max((current_time - first_workout_date).days + 1, 1)
        total_weeks = max(total_days / 7.0, 1.0)

        avg_count_per_day = round(total_count / total_days)
        avg_duration_per_day = round(total_duration / 1000 / total_days)
        avg_count_per_week = round(total_count / total_weeks)
        avg_duration_per_week = round(total_duration / 1000 / total_weeks)

    # 무릎인공관절치환술 수술 이후 누적 운동
    cumulative_count = None
    cumulative_duration = None

    surgery = db.execute(
        select(UserTreatmentModel)
        .where(
            UserTreatmentModel.user_id == user_id,
            UserTreatmentModel.treatment_name.like("%인공관절%치환술%"),
        )
        .order_by(UserTreatmentModel.occurrence_date.desc())
        .limit(1)
    ).scalar_one_or_none()

    if surgery:
        surgery_stats = db.execute(
            select(
                func.count().label("count"),
                func.coalesce(func.sum(WorkoutActivityModel.progress_duration), 0).label("duration"),
            ).where(
                WorkoutActivityModel.user_id == user_id,
                WorkoutActivityModel.is_done.is_(True),
                WorkoutActivityModel.created_at >= surgery.occurrence_date,
            )
        ).one()
        cumulative_count = surgery_stats.count
        cumulative_duration = round(int(surgery_stats.duration) / 1000)

    # 일 평균 걸음수 (전체 기간)
    daily_steps_subq = (
        select(
            cast(UserStepModel.start_at, Date).label("step_date"),
            func.sum(UserStepModel.step_count).label("daily_steps"),
        )
        .where(UserStepModel.user_id == user_id)
        .group_by(cast(UserStepModel.start_at, Date))
        .subquery()
    )

    avg_steps = db.execute(select(func.round(func.avg(daily_steps_subq.c.daily_steps)).label("avg_daily_steps"))).scalar()

    return WorkoutSummary(
        cumulative_workout_count_after_last_surgery=cumulative_count,
        cumulative_workout_duration_after_last_surgery=cumulative_duration,
        average_workout_count_per_week=avg_count_per_week,
        average_workout_duration_per_week=avg_duration_per_week,
        average_workout_count_per_day=avg_count_per_day,
        average_workout_duration_per_day=avg_duration_per_day,
        average_step_count_per_day=int(avg_steps or 0),
    )


def get_nfc_room_history(room_id: str, db: Session, limit: int = 20, cursor: str = None) -> list[NfcRoomHistory]:
    query = (
        select(
            NfcRoomInfoModel,
            UserModel.user_name,
            UserTenantModel.gender,
            UserTenantModel.date_of_birth,
        )
        .join(UserModel, NfcRoomInfoModel.user_id == UserModel.id)
        .join(UserTenantModel, UserModel.id == UserTenantModel.user_id)
        .where(NfcRoomInfoModel.room_id == room_id)
    )

    if cursor:
        cursor_record = db.execute(select(NfcRoomInfoModel.created_at).where(NfcRoomInfoModel.id == cursor)).scalar_one_or_none()
        if cursor_record:
            query = query.where(NfcRoomInfoModel.created_at < cursor_record)

    rows = db.execute(query.order_by(NfcRoomInfoModel.created_at.desc()).limit(limit)).all()

    return [
        NfcRoomHistory(
            id=row.NfcRoomInfoModel.id,
            user_id=row.NfcRoomInfoModel.user_id,
            room_id=row.NfcRoomInfoModel.room_id,
            created_at=row.NfcRoomInfoModel.created_at,
            expires_at=row.NfcRoomInfoModel.expires_at,
            last_read_at=row.NfcRoomInfoModel.last_read_at,
            user_name=row.user_name,
            gender=row.gender,
            date_of_birth=row.date_of_birth,
        )
        for row in rows
    ]
