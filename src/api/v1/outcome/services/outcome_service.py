from sqlalchemy.orm import Session

from src.api.auth.schemas.auth_schemas import CurrentUser
from src.api.v1.outcome.schemas.outcome_schema import FeedbackOutcome, WorkoutOutcome
from src.api.v1.outcome.services import format_datetime_utc
from src.wrs.api import outcome as external_service


def send_workout_outcome(request: WorkoutOutcome, current_user: CurrentUser, db: Session):
    workout_outcome = {
        "userUuid": current_user.user_uuid,
        "activityId": request.workout_id,
        "activityRealm": request.activity_realm,
        "beginAt": format_datetime_utc(request.start_at),
        "endAt": format_datetime_utc(request.end_at),
        "progress": request.progress,
    }
    external_service.send_workout_outcome(workout_outcome)


def send_feedback(request: FeedbackOutcome, current_user: CurrentUser, db: Session):
    feedback = {
        "userUuid": current_user.user_uuid,
        "beginAt": format_datetime_utc(request.start_at),
        "detail": {"workoutDifficulty": request.difficulty_level.value},
    }
    external_service.send_feedback(feedback)
