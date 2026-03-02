import uuid
from datetime import datetime, timedelta, timezone
from typing import List, Optional, Tuple

from sqlalchemy import Date, cast, desc, func, select, text
from sqlalchemy.orm import Session

from src.api.auth.schemas.auth_schemas import CurrentRole, CurrentTenant, CurrentUser
from src.api.v1.cms.service.member.schemas.member_history_schema import (
    MemberInfoHistory,
)
from src.api.v1.exercise.services.exercise_services import calculate_protocol_status
from src.api.v1.nfc.schemas.nfc_schema import (
    NfcBasicInfo,
    NfcBloodPressure,
    NfcBloodPressureCurrent,
    NfcBloodPressureDiff,
    NfcBloodPressureLatestEntry,
    NfcBloodPressureMonthData,
    NfcBloodSugar,
    NfcBloodSugarCurrent,
    NfcBloodSugarDiff,
    NfcBloodSugarLatestEntry,
    NfcBloodSugarMonthData,
    NfcBMI,
    NfcBMICurrent,
    NfcBMIDiff,
    NfcBMILatestEntry,
    NfcBMIMonthData,
    NfcDailyStep,
    NfcRoomHistory,
    NfcRoomResponse,
    NfcSessionResponse,
    NfcStepCount,
    NfcStepCountCurrent,
    NfcStepCountDiff,
    NfcTop5Workout,
    NfcTreatment,
    NfcWorkoutSummary,
)
from src.api.v1.summary.services import (
    calculate_bmi,
    get_blood_pressure_status,
    get_blood_sugar_status,
    get_bmi_status,
    summary_service,
)
from src.core.configs import settings
from src.core.enums.enums import BloodSugarStatus, BloodSugarType, HealthHistoryType
from src.core.exception.application_exceptions import NotFoundException
from src.core.models.models import (
    HealthHistoryModel,
    NfcRoomInfoModel,
    TenantModel,
    UserModel,
    UserStepDailyModel,
    UserTenantModel,
    UserTreatmentModel,
    WorkoutActivityModel,
)

# --- 걸음수 상태 분류 ---

STEP_COUNT_THRESHOLDS = {
    10000: "경보 수준의 빨리 걷기",
    7500: "파워워킹",
    5000: "건강증진 걷기",
    float("-inf"): "일상 걷기",
}


def _get_step_count_status(steps: int) -> str:
    if steps <= 0:
        return "미입력"
    for threshold in sorted(STEP_COUNT_THRESHOLDS.keys(), reverse=True):
        if steps >= threshold:
            return STEP_COUNT_THRESHOLDS[threshold]
    return "미입력"


# --- NFC Room 생성/조회 (기존 유지) ---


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


# --- 유틸리티 ---


def _generate_rolling_12_months() -> List[dict]:
    """현재 월부터 과거 12개월을 생성한다 (오래된 순)."""
    now = datetime.now(timezone.utc)
    months = []
    for i in range(11, -1, -1):
        year = now.year
        month = now.month - i
        while month <= 0:
            month += 12
            year -= 1
        db_format = f"{year}-{month:02d}"
        months.append({"db_format": db_format})
    return months


def _to_kst_date_str(dt: Optional[datetime]) -> str:
    """UTC datetime → KST YYYY-MM-DD 문자열."""
    if dt is None:
        return ""
    kst_dt = dt + timedelta(hours=9)
    return kst_dt.strftime("%Y-%m-%d")


def _to_kst_datetime_str(dt: Optional[datetime]) -> str:
    """UTC datetime → KST 'YYYY-MM-DD HH:MM' 문자열."""
    if dt is None:
        return ""
    kst_dt = dt + timedelta(hours=9)
    return kst_dt.strftime("%Y-%m-%d %H:%M")


# --- 직전 방문 정보 ---


def _get_previous_visit_info(room_id: str, user_id: str, current_session_id: str, db: Session) -> Tuple[Optional[datetime], int]:
    """직전 방문 datetime(UTC)과 총 방문 횟수를 반환."""
    previous_room = db.execute(
        select(NfcRoomInfoModel)
        .where(
            NfcRoomInfoModel.room_id == room_id,
            NfcRoomInfoModel.user_id == user_id,
            NfcRoomInfoModel.id != current_session_id,
            NfcRoomInfoModel.last_read_at.is_not(None),
        )
        .order_by(NfcRoomInfoModel.created_at.desc())
        .limit(1)
    ).scalar_one_or_none()

    previous_visit_dt = previous_room.last_read_at if previous_room else None

    total_count = (
        db.execute(
            select(func.count())
            .select_from(NfcRoomInfoModel)
            .where(
                NfcRoomInfoModel.room_id == room_id,
                NfcRoomInfoModel.user_id == user_id,
            )
        ).scalar()
        or 0
    )

    return previous_visit_dt, total_count


# --- 건강 이력 헬퍼 ---


def _get_latest_health_record(
    db: Session, user_id: str, tenant_id: str, health_type: HealthHistoryType
) -> Optional[HealthHistoryModel]:
    """가장 최신 건강 이력 한 건 조회."""
    return db.execute(
        select(HealthHistoryModel)
        .where(
            HealthHistoryModel.user_id == user_id,
            HealthHistoryModel.tenant_id == tenant_id,
            HealthHistoryModel.type == health_type.value,
        )
        .order_by(desc(HealthHistoryModel.created_at))
        .limit(1)
    ).scalar_one_or_none()


def _get_health_record_at_date(
    db: Session, user_id: str, tenant_id: str, health_type: HealthHistoryType, cutoff_dt: datetime
) -> Optional[HealthHistoryModel]:
    """cutoff_dt 이전 가장 최근 건강 이력 한 건."""
    return db.execute(
        select(HealthHistoryModel)
        .where(
            HealthHistoryModel.user_id == user_id,
            HealthHistoryModel.tenant_id == tenant_id,
            HealthHistoryModel.type == health_type.value,
            HealthHistoryModel.created_at <= cutoff_dt,
        )
        .order_by(desc(HealthHistoryModel.created_at))
        .limit(1)
    ).scalar_one_or_none()


def _get_all_health_records_for_months(
    db: Session, user_id: str, tenant_id: str, months: List[str], health_type: HealthHistoryType
) -> List[HealthHistoryModel]:
    """12개월 건강 이력 전체 조회 (월별 모든 레코드, created_at 내림차순)."""
    return list(
        db.execute(
            select(HealthHistoryModel)
            .where(
                HealthHistoryModel.user_id == user_id,
                HealthHistoryModel.tenant_id == tenant_id,
                HealthHistoryModel.type == health_type.value,
                HealthHistoryModel.month.in_(months),
            )
            .order_by(HealthHistoryModel.month.desc(), desc(HealthHistoryModel.created_at))
        )
        .scalars()
        .all()
    )


# --- 혈당 대표값 결정 ---


def _determine_blood_sugar_representative(after_meal: Optional[float], fasting: Optional[float]) -> Tuple[int, str]:
    """afterMeal/fasting에서 대표 혈당값과 상태 문자열을 결정."""
    if (not after_meal or after_meal <= 0) and (not fasting or fasting <= 0):
        return 0, ""

    if not after_meal or after_meal <= 0:
        status = get_blood_sugar_status(fasting, BloodSugarType.FASTING)
        return int(fasting), (status.value if status else "")

    if not fasting or fasting <= 0:
        status = get_blood_sugar_status(after_meal, BloodSugarType.AFTER_MEAL)
        return int(after_meal), (status.value if status else "")

    after_meal_status = get_blood_sugar_status(after_meal, BloodSugarType.AFTER_MEAL)
    fasting_status = get_blood_sugar_status(fasting, BloodSugarType.FASTING)

    if not after_meal_status or not fasting_status:
        return int(fasting), (fasting_status.value if fasting_status else "")

    priority_order = [
        BloodSugarStatus.NORMAL,
        BloodSugarStatus.HYPOGLYCEMIA,
        BloodSugarStatus.CAUTION,
        BloodSugarStatus.DIABETES_RISK,
        BloodSugarStatus.DIABETES,
    ]

    if priority_order.index(after_meal_status) >= priority_order.index(fasting_status):
        return int(after_meal), after_meal_status.value
    else:
        return int(fasting), fasting_status.value


# --- BMI 빌더 ---


def _build_bmi_data(user_id: str, tenant_id: str, previous_visit_dt: Optional[datetime], db: Session) -> NfcBMI:
    # 현재 (가장 최신)
    current_record = _get_latest_health_record(db, user_id, tenant_id, HealthHistoryType.BMI)
    cur_height = 0.0
    cur_weight = 0.0
    cur_bmi = 0.0
    current = NfcBMICurrent()

    if current_record and current_record.metric_primary and current_record.metric_secondary:
        cur_height = current_record.metric_primary
        cur_weight = current_record.metric_secondary
        cur_bmi = calculate_bmi(cur_weight, cur_height)
        cur_status = get_bmi_status(cur_weight, cur_height)
        current = NfcBMICurrent(
            bmi=cur_bmi, height=cur_height, weight=cur_weight, status=(cur_status.value if cur_status else "")
        )

    # 직전 방문 데이터
    previous = {}
    prev_weight = 0.0
    prev_bmi = 0.0
    if previous_visit_dt:
        prev_record = _get_health_record_at_date(db, user_id, tenant_id, HealthHistoryType.BMI, previous_visit_dt)
        if prev_record and prev_record.metric_primary and prev_record.metric_secondary:
            prev_height = prev_record.metric_primary
            prev_weight = prev_record.metric_secondary
            prev_bmi = calculate_bmi(prev_weight, prev_height)
            prev_status = get_bmi_status(prev_weight, prev_height)
            previous = {
                "bmi": prev_bmi,
                "height": prev_height,
                "weight": prev_weight,
                "status": (prev_status.value if prev_status else ""),
            }

    # 증감
    diff = NfcBMIDiff(
        weight=round(cur_weight - prev_weight, 2) if previous else 0.0,
        bmi=round(cur_bmi - prev_bmi, 2) if previous else 0.0,
    )

    # 차트 데이터 (최근 12개월, 최신→과거 순)
    months_config = list(reversed(_generate_rolling_12_months()))
    db_months = [m["db_format"] for m in months_config]
    all_records = _get_all_health_records_for_months(db, user_id, tenant_id, db_months, HealthHistoryType.BMI)

    chart_data = []
    for mc in months_config:
        month_str = mc["db_format"]
        month_records = [r for r in all_records if r.month == month_str]
        entries = [
            NfcBMILatestEntry(
                entry_date=_to_kst_datetime_str(r.created_at),
                height=r.metric_primary or 0.0,
                weight=r.metric_secondary or 0.0,
            )
            for r in month_records[:3]
        ]
        chart_data.append(NfcBMIMonthData(month=month_str, input_count=len(month_records), latest=entries))

    return NfcBMI(current=current, previous=previous, diff=diff, chart_data=chart_data)


# --- 혈압 빌더 ---


def _build_blood_pressure_data(
    user_id: str, tenant_id: str, previous_visit_dt: Optional[datetime], db: Session
) -> NfcBloodPressure:
    # 현재
    current_record = _get_latest_health_record(db, user_id, tenant_id, HealthHistoryType.BLOOD_PRESSURE)
    cur_systolic = 0
    cur_diastolic = 0
    current = NfcBloodPressureCurrent()

    if current_record and current_record.metric_primary and current_record.metric_secondary:
        cur_systolic = int(current_record.metric_primary)
        cur_diastolic = int(current_record.metric_secondary)
        cur_status = get_blood_pressure_status(cur_systolic, cur_diastolic)
        current = NfcBloodPressureCurrent(
            systolic=cur_systolic, diastolic=cur_diastolic, status=(cur_status.value if cur_status else "")
        )

    # 직전 방문 데이터
    previous = {}
    prev_systolic = 0
    prev_diastolic = 0
    if previous_visit_dt:
        prev_record = _get_health_record_at_date(db, user_id, tenant_id, HealthHistoryType.BLOOD_PRESSURE, previous_visit_dt)
        if prev_record and prev_record.metric_primary and prev_record.metric_secondary:
            prev_systolic = int(prev_record.metric_primary)
            prev_diastolic = int(prev_record.metric_secondary)
            prev_status = get_blood_pressure_status(prev_systolic, prev_diastolic)
            previous = {
                "systolic": prev_systolic,
                "diastolic": prev_diastolic,
                "status": (prev_status.value if prev_status else ""),
            }

    # 증감
    diff = NfcBloodPressureDiff(
        systolic=cur_systolic - prev_systolic if previous else 0,
        diastolic=cur_diastolic - prev_diastolic if previous else 0,
    )

    # 차트 데이터
    months_config = list(reversed(_generate_rolling_12_months()))
    db_months = [m["db_format"] for m in months_config]
    all_records = _get_all_health_records_for_months(db, user_id, tenant_id, db_months, HealthHistoryType.BLOOD_PRESSURE)

    chart_data = []
    for mc in months_config:
        month_str = mc["db_format"]
        month_records = [r for r in all_records if r.month == month_str]
        entries = [
            NfcBloodPressureLatestEntry(
                entry_date=_to_kst_datetime_str(r.created_at),
                systolic=int(r.metric_primary or 0),
                diastolic=int(r.metric_secondary or 0),
            )
            for r in month_records[:3]
        ]
        chart_data.append(NfcBloodPressureMonthData(month=month_str, input_count=len(month_records), latest=entries))

    return NfcBloodPressure(current=current, previous=previous, diff=diff, chart_data=chart_data)


# --- 혈당 빌더 ---


def _build_blood_sugar_data(user_id: str, tenant_id: str, previous_visit_dt: Optional[datetime], db: Session) -> NfcBloodSugar:
    # 현재
    current_record = _get_latest_health_record(db, user_id, tenant_id, HealthHistoryType.BLOOD_SUGAR)
    cur_blood_sugar = 0
    cur_after_meal = 0
    cur_fasting = 0
    current = NfcBloodSugarCurrent()

    if current_record:
        raw_after_meal = (
            current_record.metric_primary if current_record.metric_primary and current_record.metric_primary > 0 else None
        )
        raw_fasting = (
            current_record.metric_secondary if current_record.metric_secondary and current_record.metric_secondary > 0 else None
        )
        cur_blood_sugar, cur_status = _determine_blood_sugar_representative(raw_after_meal, raw_fasting)
        cur_after_meal = int(raw_after_meal or 0)
        cur_fasting = int(raw_fasting or 0)
        current = NfcBloodSugarCurrent(
            blood_sugar=cur_blood_sugar, after_meal=cur_after_meal, fasting=cur_fasting, status=cur_status
        )

    # 직전 방문 데이터
    previous = {}
    prev_blood_sugar = 0
    prev_after_meal = 0
    prev_fasting = 0
    if previous_visit_dt:
        prev_record = _get_health_record_at_date(db, user_id, tenant_id, HealthHistoryType.BLOOD_SUGAR, previous_visit_dt)
        if prev_record:
            p_after_meal = prev_record.metric_primary if prev_record.metric_primary and prev_record.metric_primary > 0 else None
            p_fasting = (
                prev_record.metric_secondary if prev_record.metric_secondary and prev_record.metric_secondary > 0 else None
            )
            prev_blood_sugar, prev_status = _determine_blood_sugar_representative(p_after_meal, p_fasting)
            prev_after_meal = int(p_after_meal or 0)
            prev_fasting = int(p_fasting or 0)
            previous = {
                "bloodSugar": prev_blood_sugar,
                "afterMeal": prev_after_meal,
                "fasting": prev_fasting,
                "status": prev_status,
            }

    # 증감
    diff = NfcBloodSugarDiff(
        blood_sugar=cur_blood_sugar - prev_blood_sugar if previous else 0,
        after_meal=cur_after_meal - prev_after_meal if previous else 0,
        fasting=cur_fasting - prev_fasting if previous else 0,
    )

    # 차트 데이터
    months_config = list(reversed(_generate_rolling_12_months()))
    db_months = [m["db_format"] for m in months_config]
    all_records = _get_all_health_records_for_months(db, user_id, tenant_id, db_months, HealthHistoryType.BLOOD_SUGAR)

    chart_data = []
    for mc in months_config:
        month_str = mc["db_format"]
        month_records = [r for r in all_records if r.month == month_str]
        entries = []
        for r in month_records[:3]:
            r_after_meal = r.metric_primary if r.metric_primary and r.metric_primary > 0 else None
            r_fasting = r.metric_secondary if r.metric_secondary and r.metric_secondary > 0 else None
            r_blood_sugar, _ = _determine_blood_sugar_representative(r_after_meal, r_fasting)
            entries.append(
                NfcBloodSugarLatestEntry(
                    entry_date=_to_kst_datetime_str(r.created_at),
                    blood_sugar=r_blood_sugar,
                    after_meal=int(r_after_meal or 0),
                    fasting=int(r_fasting or 0),
                )
            )
        chart_data.append(NfcBloodSugarMonthData(month=month_str, input_count=len(month_records), latest=entries))

    return NfcBloodSugar(current=current, previous=previous, diff=diff, chart_data=chart_data)


# --- 걸음수 빌더 ---


def _get_daily_step_avg(db: Session, user_id: str, tenant_id: str, start_date, end_date) -> int:
    """기간 내 일 평균 걸음수 (걸음이 있는 날만)."""
    result = db.execute(
        select(
            func.sum(UserStepDailyModel.total_steps).label("total"),
            func.count().label("step_days"),
        ).where(
            UserStepDailyModel.user_id == user_id,
            UserStepDailyModel.tenant_id == tenant_id,
            UserStepDailyModel.start_date >= start_date,
            UserStepDailyModel.start_date <= end_date,
            UserStepDailyModel.total_steps > 0,
        )
    ).one()
    if result.step_days and result.step_days > 0 and result.total:
        return round(result.total / result.step_days)
    return 0


def _build_step_count_data(user_id: str, tenant_id: str, previous_visit_dt: Optional[datetime], db: Session) -> NfcStepCount:
    now_utc = datetime.now(timezone.utc)
    today_kst = (now_utc + timedelta(hours=9)).date()
    start_30_days = today_kst - timedelta(days=29)

    # 현재 (최근 30일 평균)
    cur_avg_steps = _get_daily_step_avg(db, user_id, tenant_id, start_30_days, today_kst)
    current = NfcStepCountCurrent(steps=cur_avg_steps, status=_get_step_count_status(cur_avg_steps))

    # 직전 방문 기준 30일 평균
    previous = {}
    prev_avg_steps = 0
    if previous_visit_dt:
        prev_date_kst = (previous_visit_dt + timedelta(hours=9)).date()
        prev_start_30 = prev_date_kst - timedelta(days=29)
        prev_avg_steps = _get_daily_step_avg(db, user_id, tenant_id, prev_start_30, prev_date_kst)
        if prev_avg_steps > 0:
            previous = {"steps": prev_avg_steps, "status": _get_step_count_status(prev_avg_steps)}

    # 증감
    diff = NfcStepCountDiff(steps=cur_avg_steps - prev_avg_steps if previous else 0)

    # 최근 30일 일별 데이터
    daily_records = list(
        db.execute(
            select(UserStepDailyModel)
            .where(
                UserStepDailyModel.user_id == user_id,
                UserStepDailyModel.tenant_id == tenant_id,
                UserStepDailyModel.start_date >= start_30_days,
                UserStepDailyModel.start_date <= today_kst,
            )
            .order_by(UserStepDailyModel.start_date.desc())
        )
        .scalars()
        .all()
    )

    daily_map = {r.start_date: r.total_steps or 0 for r in daily_records}
    latest = []
    for i in range(30):
        day = today_kst - timedelta(days=i)
        latest.append(NfcDailyStep(day=day.strftime("%Y-%m-%d"), step_count=daily_map.get(day, 0)))

    # 30일 일평균 이동거리(km) 및 이동속도(km/h) — STRIDE_LENGTH=60cm 기준
    stride_cm = 60
    active_days = [r for r in daily_records if (r.total_steps or 0) > 0]
    total_distance_km = sum((r.total_steps or 0) * stride_cm / 100_000 for r in active_days)
    total_time_hours = sum((r.total_time or 0) / 3600 for r in active_days)

    avg_distance = round(total_distance_km / len(active_days), 1) if active_days else 0.0
    avg_velocity = round(total_distance_km / total_time_hours, 1) if total_time_hours > 0 else 0.0

    return NfcStepCount(
        current=current,
        previous=previous,
        diff=diff,
        average_distance=avg_distance,
        average_velocity=avg_velocity,
        latest=latest,
    )


# --- 운동 요약 빌더 ---


def _build_workout_summary_data(
    user_id: str,
    tenant_id: str,
    previous_visit_dt: Optional[datetime],
    fake_current_user: CurrentUser,
    member: MemberInfoHistory,
    db: Session,
) -> NfcWorkoutSummary:
    current_time = datetime.now(timezone.utc)

    # Top 5 운동 부위 (현재)
    top5_query = text(
        """
        SELECT item->>'name' AS body_part, COUNT(*) AS count
        FROM workouts_activity,
             jsonb_array_elements(
               CASE
                 WHEN body_parts IS NULL OR body_parts = '' THEN '[]'::jsonb
                 ELSE body_parts::jsonb
               END
             ) AS item
        WHERE user_id = :user_id AND is_done = true
        GROUP BY body_part
        ORDER BY count DESC
        LIMIT 5
    """
    )
    current_top5_rows = db.execute(top5_query, {"user_id": user_id}).fetchall()

    # 직전 방문 시점까지의 Top 5 (diff 계산용)
    prev_top5_map = {}
    if previous_visit_dt:
        prev_top5_query = text(
            """
            SELECT item->>'name' AS body_part, COUNT(*) AS count
            FROM workouts_activity,
                 jsonb_array_elements(
                   CASE
                     WHEN body_parts IS NULL OR body_parts = '' THEN '[]'::jsonb
                     ELSE body_parts::jsonb
                   END
                 ) AS item
            WHERE user_id = :user_id AND is_done = true AND created_at <= :cutoff
            GROUP BY body_part
        """
        )
        prev_rows = db.execute(prev_top5_query, {"user_id": user_id, "cutoff": previous_visit_dt}).fetchall()
        prev_top5_map = {row.body_part: row.count for row in prev_rows}

    top5_workouts = []
    for row in current_top5_rows:
        diff_val = None
        if previous_visit_dt and row.body_part in prev_top5_map:
            diff_val = row.count - prev_top5_map[row.body_part]
        top5_workouts.append(NfcTop5Workout(body_part=row.body_part, count=row.count, diff=diff_val))

    # 운동 통계
    workout_stats = db.execute(
        select(
            func.count().label("total_count"),
            func.coalesce(func.sum(WorkoutActivityModel.progress_duration), 0).label("total_duration"),
            func.min(WorkoutActivityModel.created_at).label("first_workout_date"),
            func.count(func.distinct(cast(WorkoutActivityModel.created_at, Date))).label("distinct_days"),
        ).where(
            WorkoutActivityModel.user_id == user_id,
            WorkoutActivityModel.is_done.is_(True),
        )
    ).one()

    total_count = workout_stats.total_count
    total_duration_ms = int(workout_stats.total_duration)
    first_workout_date = workout_stats.first_workout_date
    distinct_days = workout_stats.distinct_days

    avg_day_per_week = 0
    avg_duration_per_day = 0
    avg_count_per_day = 0

    if first_workout_date and total_count > 0:
        if first_workout_date.tzinfo is None:
            first_workout_date = first_workout_date.replace(tzinfo=timezone.utc)
        total_days = max((current_time - first_workout_date).days + 1, 1)
        total_weeks = max(total_days / 7.0, 1.0)

        avg_day_per_week = round(distinct_days / total_weeks)
        avg_count_per_day = round(total_count / total_days)
        avg_duration_per_day = round(total_duration_ms / 1000 / 60 / total_days)

    # 그룹 평균 (summary_service 재사용)
    end_date = current_time.date()
    start_date = end_date - timedelta(days=29)

    my_avg = 0
    healthy_avg = 0
    cohort_avg = 0
    try:
        workout_time = summary_service.get_workout_time_chart(start_date, end_date, fake_current_user, db, member)
        my_avg = workout_time.my_average
        healthy_avg = workout_time.normal_group_average
        cohort_avg = workout_time.rehab_group_average or 0
    except Exception:
        pass

    return NfcWorkoutSummary(
        top5_workouts=top5_workouts,
        average_workout_day_per_week=avg_day_per_week,
        average_workout_duration_per_day=avg_duration_per_day,
        average_workout_count_per_day=avg_count_per_day,
        healthy_group_average=healthy_avg,
        cohort_average=cohort_avg,
        my_average=my_avg,
    )


# --- 메인 응답 빌드 ---


def _build_patient_response(user_id: str, db: Session, room_id: str = None, session_id: str = None) -> NfcRoomResponse:
    current_time = datetime.now(timezone.utc)

    # 유저/테넌트 정보
    user = db.execute(select(UserModel).where(UserModel.id == user_id)).scalar_one_or_none()
    if not user:
        raise NotFoundException("User not found")

    user_tenant = db.execute(select(UserTenantModel).where(UserTenantModel.user_id == user_id)).scalar_one_or_none()
    if not user_tenant:
        raise NotFoundException("User tenant not found")

    tenant_id = user_tenant.tenant_id
    role_id = user_tenant.role_id

    tenant = db.execute(select(TenantModel).where(TenantModel.id == tenant_id)).scalar_one_or_none()
    tenant_name = tenant.name if tenant else ""

    # 직전 방문 정보
    # TODO: 테스트용 — 해당 유저+방의 첫 번째 세션 일자를 직전 방문일로 사용
    # 실제 배포 시 아래 블록으로 복원 필요:
    # previous_visit_dt = None
    # total_visit_count = 0
    # previous_visited_at_str = None
    # if room_id and session_id:
    #     previous_visit_dt, total_visit_count = _get_previous_visit_info(room_id, user_id, session_id, db)
    #     if previous_visit_dt:
    #         previous_visited_at_str = _to_kst_date_str(previous_visit_dt)
    previous_visit_dt = None
    total_visit_count = 0
    previous_visited_at_str = None
    if room_id:
        first_session = db.execute(
            select(NfcRoomInfoModel)
            .where(
                NfcRoomInfoModel.room_id == room_id,
                NfcRoomInfoModel.user_id == user_id,
            )
            .order_by(NfcRoomInfoModel.created_at.asc())
            .limit(1)
        ).scalar_one_or_none()
        if first_session and first_session.created_at:
            previous_visit_dt = first_session.created_at
            if previous_visit_dt.tzinfo is None:
                previous_visit_dt = previous_visit_dt.replace(tzinfo=timezone.utc)
            previous_visited_at_str = _to_kst_date_str(previous_visit_dt)
        total_visit_count = (
            db.execute(
                select(func.count())
                .select_from(NfcRoomInfoModel)
                .where(
                    NfcRoomInfoModel.room_id == room_id,
                    NfcRoomInfoModel.user_id == user_id,
                )
            ).scalar()
            or 0
        )

    # basicInfo
    basic_info = NfcBasicInfo(
        name=user.user_name or "",
        date_of_birth=user_tenant.date_of_birth,
        gender=user_tenant.gender or "",
        previous_visited_at=previous_visited_at_str,
        total_visit_count=total_visit_count,
    )

    # treatments
    user_treatments = list(
        db.execute(
            select(UserTreatmentModel).where(
                UserTreatmentModel.user_id == user_id,
                UserTreatmentModel.tenant_id == tenant_id,
            )
        )
        .scalars()
        .all()
    )
    treatments = [
        NfcTreatment(
            id=t.treatment_uuid,
            name=t.treatment_name,
            occurrence_date=t.occurrence_date,
            protocol_status=calculate_protocol_status(t),
        )
        for t in user_treatments
    ]

    # 건강 데이터
    bmi = _build_bmi_data(user_id, tenant_id, previous_visit_dt, db)
    blood_pressure = _build_blood_pressure_data(user_id, tenant_id, previous_visit_dt, db)
    blood_sugar = _build_blood_sugar_data(user_id, tenant_id, previous_visit_dt, db)
    step_count = _build_step_count_data(user_id, tenant_id, previous_visit_dt, db)

    # radar chart / body score (기존 summary_service 재사용)
    fake_current_user = CurrentUser(
        user_id=user_id,
        phone="",
        role=CurrentRole(id=role_id, name=""),
        tenant=CurrentTenant(id=tenant_id, name=tenant_name),
    )
    member = MemberInfoHistory(id=user_id, belong_id=tenant_id, role=role_id)

    end_date = current_time.date()
    start_date = end_date - timedelta(days=6)
    radar_chart = summary_service.get_radar_data(start_date, end_date, fake_current_user, db, member)
    body_score = summary_service.get_body_score(fake_current_user, db, member)

    # 운동 요약
    workout_summary = _build_workout_summary_data(user_id, tenant_id, previous_visit_dt, fake_current_user, member, db)

    return NfcRoomResponse(
        basic_info=basic_info,
        treatments=treatments,
        bmi=bmi,
        blood_pressure=blood_pressure,
        blood_sugar=blood_sugar,
        step_count=step_count,
        radar_chart=radar_chart,
        body_score=body_score,
        workout_summary=workout_summary,
    )


# --- 엔드포인트 핸들러 ---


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

    response = _build_patient_response(nfc_room.user_id, db, room_id=nfc_room.room_id, session_id=session_id)

    # 조회 성공 → last_read_at 기록
    nfc_room.last_read_at = current_time
    db.commit()

    return response


def get_patient_data(user_id: str, db: Session) -> NfcRoomResponse:
    # 해당 유저의 가장 최근 방문 진료실(room_id)을 조회
    latest_session = db.execute(
        select(NfcRoomInfoModel).where(NfcRoomInfoModel.user_id == user_id).order_by(NfcRoomInfoModel.created_at.desc()).limit(1)
    ).scalar_one_or_none()

    room_id = latest_session.room_id if latest_session else None
    return _build_patient_response(user_id, db, room_id=room_id)


# --- 방문 이력 (기존 유지) ---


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
