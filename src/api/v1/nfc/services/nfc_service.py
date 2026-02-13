import uuid
from datetime import datetime, timedelta, timezone

from sqlalchemy import Date, case, cast, func, select, text
from sqlalchemy.orm import Session

from src.api.auth.schemas.auth_schemas import CurrentRole, CurrentTenant, CurrentUser
from src.api.v1.cms.service.member.schemas.member_history_schema import (
    MemberInfoHistory,
)
from src.api.v1.exercise.services import exercise_services
from src.api.v1.nfc.schemas.nfc_schema import (
    NfcRoomHistory,
    NfcRoomResponse,
    NfcSessionResponse,
    StepCountInfo,
    Top5Workout,
)
from src.api.v1.summary.services import summary_service
from src.core.configs import settings
from src.core.exception.application_exceptions import NotFoundException
from src.core.models.models import (
    NfcRoomInfoModel,
    TenantModel,
    UserModel,
    UserStepModel,
    UserTenantModel,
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


def _build_patient_response(user_id: str, db: Session, expires_at: datetime = None) -> NfcRoomResponse:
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
    bmi = summary_service.get_bmi_chart(fake_current_user, db, member)
    blood_sugar = summary_service.get_blood_sugar_chart(fake_current_user, db, member)
    blood_pressure = summary_service.get_blood_pressure_chart(fake_current_user, db, member)

    end_date = current_time.date()
    start_date = end_date - timedelta(days=6)
    radar_chart = summary_service.get_radar_data(start_date, end_date, fake_current_user, db, member)

    body_score = summary_service.get_body_score(fake_current_user, db, member)
    step_count_info = get_step_count_info(user_id, current_time, db)
    top5_workouts = get_top5_workouts(user_id, db)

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
    )


def get_nfc_room_data(session_id: str, db: Session) -> NfcRoomResponse:
    current_time = datetime.now(timezone.utc)

    nfc_room = db.execute(select(NfcRoomInfoModel).where(NfcRoomInfoModel.id == session_id)).scalar_one_or_none()

    if not nfc_room:
        raise NotFoundException("NFC session not found")

    if nfc_room.expires_at is not None:
        expires_at = nfc_room.expires_at
        if expires_at.tzinfo is None:
            expires_at = expires_at.replace(tzinfo=timezone.utc)
        if expires_at <= current_time:
            raise NotFoundException("NFC session expired")

    response = _build_patient_response(nfc_room.user_id, db, nfc_room.expires_at)

    # 조회 성공 → last_read_at 기록
    nfc_room.last_read_at = current_time
    db.commit()

    return response


def get_patient_data(user_id: str, db: Session) -> NfcRoomResponse:
    return _build_patient_response(user_id, db)


def get_step_count_info(user_id: str, current_time: datetime, db: Session) -> StepCountInfo:
    today = current_time.date()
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

    result = db.execute(
        select(
            func.round(func.avg(daily_steps_subq.c.daily_steps)).label("avg_steps_7_days"),
            func.max(
                case(
                    (daily_steps_subq.c.step_date == today, daily_steps_subq.c.daily_steps),
                    else_=0,
                )
            ).label("today_steps"),
        )
    ).one()

    return StepCountInfo(
        today=int(result.today_steps or 0),
        average=int(result.avg_steps_7_days or 0),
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


def get_nfc_room_history(room_id: str, db: Session) -> list[NfcRoomHistory]:
    rows = db.execute(
        select(
            NfcRoomInfoModel,
            UserModel.user_name,
            UserTenantModel.gender,
            UserTenantModel.date_of_birth,
        )
        .join(UserModel, NfcRoomInfoModel.user_id == UserModel.id)
        .join(UserTenantModel, UserModel.id == UserTenantModel.user_id)
        .where(NfcRoomInfoModel.room_id == room_id)
        .order_by(NfcRoomInfoModel.created_at.desc())
    ).all()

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
