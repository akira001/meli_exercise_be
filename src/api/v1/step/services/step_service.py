from datetime import date, datetime, time, timezone
from typing import List

from sqlalchemy import Date, cast, select
from sqlalchemy.orm import Session

from src.api.auth.schemas.auth_schemas import CurrentUser
from src.api.v1.step.schemas.step_schema import StepInfo, StepInfoDaily, StepMessage
from src.api.v1.summary.repository.summary_repository import get_total_step_count
from src.api.v1.workout.services import format_datetime_utc
from src.core.constants.data_constants import STRIDE_LENGTH
from src.core.constants.step_core_constants import WALKING_MESSAGES, WALKING_TITLE
from src.core.enums.enums import NoticeType
from src.core.models.models import (
    UserNotificationModel,
    UserStepDailyModel,
    UserStepModel,
)
from src.core.utils.function_utils import (
    calculate_average_speed,
    calculate_distance,
    calculate_step_per_minute,
    get_step_message_by_type,
    get_walking_type,
    round_float,
)
from src.scheduler import tasks
from src.wrs.api import outcome as outcome_service


def send_step_count(requests: List[StepInfo], user: CurrentUser, db: Session):
    user_steps = []
    steps_info = []
    current_time = datetime.now(timezone.utc)
    for step_info in requests:
        user_steps.append(
            UserStepModel(
                user_id=user.user_id,
                tenant_id=user.tenant.id,
                step_count=step_info.step_count,
                start_at=step_info.start_at,
                end_at=step_info.end_at,
                created_at=current_time,
                updated_at=current_time,
            )
        )
        steps_info.append(
            {
                "beginAt": format_datetime_utc(step_info.start_at),
                "endAt": format_datetime_utc(step_info.end_at),
                "stepCount": step_info.step_count,
                "stepDuration": step_info.step_duration,
            }
        )

    outcome_service.send_step_count({"userUuid": user.user_uuid or user.user_id, "stepInfo": steps_info})

    db.bulk_save_objects(user_steps)
    db.commit()

    send_notification(user.user_id, user.tenant.id, user.gender, db)


def send_notification(user_id: str, tenant_id: str, gender: str, db):
    total_steps, total_duration_minutes = calculate_steps_today(user_id, tenant_id, db)
    if total_steps >= 10000 and total_duration_minutes > 0:
        title, message = get_message_from_steps(total_steps, total_duration_minutes, user_id, tenant_id, gender, db)
        if title and message:
            tasks.step_job(user_id, tenant_id, title, message)


def get_message_from_steps(
    total_steps: int, total_duration_minutes: int, user_id: str, tenant_id: str, gender: str, db: Session
) -> tuple[str, str]:
    current_time = datetime.now(timezone.utc)
    notification_exists = db.execute(
        select(1)
        .where(
            UserNotificationModel.user_id == user_id,
            UserNotificationModel.tenant_id == tenant_id,
            UserNotificationModel.notice_type == NoticeType.WORKOUT_STEPS,
            UserNotificationModel.status_fcm.is_(True),
            cast(UserNotificationModel.created_at, Date) == current_time.date(),
        )
        .limit(1)
    ).scalar()

    if notification_exists:
        return "", ""

    steps_per_minute = total_steps / total_duration_minutes

    walking_message = ""
    for w_type, params in WALKING_MESSAGES.items():
        gender_range = params["steps_per_minute"].get(gender, [0, 0])
        if gender_range[0] <= steps_per_minute < gender_range[1]:
            walking_message = params["message"]
            break

    return WALKING_TITLE, walking_message


def calculate_steps_today(user_id: str, tenant_id: str, db: Session) -> tuple[int, int]:
    current_time = datetime.now(timezone.utc)
    steps = (
        db.execute(
            select(UserStepModel)
            .where(
                UserStepModel.user_id == user_id,
                UserStepModel.tenant_id == tenant_id,
                UserStepModel.step_count > 0,
                cast(UserStepModel.start_at, Date) >= current_time.date(),
                UserStepModel.end_at <= current_time,
            )
            .order_by(UserStepModel.start_at)
        )
        .scalars()
        .all()
    )

    if not steps:
        return 0, 0

    total_steps = 0
    total_duration_minutes = 0

    for step_record in steps:
        if step_record.start_at and step_record.end_at:
            duration_minutes = (step_record.end_at - step_record.start_at).total_seconds() / 60
            total_steps += step_record.step_count
            total_duration_minutes += duration_minutes

    return total_steps, total_duration_minutes


def get_step_daily(start_date: date, user: CurrentUser, db: Session) -> StepInfoDaily:
    user_step_daily = db.execute(
        select(UserStepDailyModel).where(
            UserStepDailyModel.user_id == user.user_id,
            UserStepDailyModel.tenant_id == user.tenant.id,
            UserStepDailyModel.start_date == start_date,
        )
    ).scalar_one_or_none()

    if not user_step_daily:
        return StepInfoDaily(
            start_date=start_date,
            total_steps=0,
            total_time=0,
        )

    return StepInfoDaily(
        start_date=user_step_daily.start_date,
        total_steps=user_step_daily.total_steps or 0,
        total_time=user_step_daily.total_time or 0,
    )


def send_step_count_daily(requests: StepInfoDaily, user: CurrentUser, db: Session):
    user_step_daily = db.execute(
        select(UserStepDailyModel).where(
            UserStepDailyModel.user_id == user.user_id,
            UserStepDailyModel.tenant_id == user.tenant.id,
            UserStepDailyModel.start_date == requests.start_date,
        )
    ).scalar_one_or_none()

    current_time = datetime.now(timezone.utc)
    if user_step_daily:
        user_step_daily.total_steps = requests.total_steps
        user_step_daily.total_time = requests.total_time
        user_step_daily.updated_at = current_time
    else:
        user_step_daily_new = UserStepDailyModel(
            user_id=user.user_id,
            tenant_id=user.tenant.id,
            start_date=requests.start_date,
            total_steps=requests.total_steps,
            total_time=requests.total_time,
            created_at=current_time,
            updated_at=current_time,
        )
        db.add(user_step_daily_new)

    db.commit()


def get_step_message(start_date: date, user: CurrentUser, db: Session) -> StepMessage:
    now = datetime.now(timezone.utc)

    if start_date == now.date():
        start_time = datetime.combine(start_date, time.min).replace(tzinfo=timezone.utc)
        end_time = now
    else:
        start_time = datetime.combine(start_date, time.min).replace(tzinfo=timezone.utc)
        end_time = datetime.combine(start_date, time.max).replace(tzinfo=timezone.utc)

    total_step = get_total_step_count(start_time, end_time, user.user_id, user.tenant.id, db)
    step_count, duration_seconds = total_step if total_step else (0, 0)
    duration_minutes = (duration_seconds or 0) / 60

    if duration_minutes > 0:
        steps_per_minute = calculate_step_per_minute(step_count, duration_minutes)
        walking_type = get_walking_type(steps_per_minute)
        message = get_step_message_by_type(walking_type)
        distance = calculate_distance(step_count, STRIDE_LENGTH)
        avg_speed = calculate_average_speed(distance, duration_minutes)

        return StepMessage(
            message=message,
            distance=round_float(distance),
            avg_speed=round_float(avg_speed),
            step_per_minute=steps_per_minute,
            total_step=step_count,
            total_time=duration_seconds,
        )
    else:
        return StepMessage(
            message="",
            distance=0,
            avg_speed=0,
            step_per_minute=0,
            total_time=0,
            total_step=0,
        )
