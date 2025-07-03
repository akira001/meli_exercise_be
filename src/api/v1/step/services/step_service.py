from typing import List

from sqlalchemy.orm import Session

from src.api.auth.schemas.auth_schemas import CurrentUser
from src.api.v1.step.schemas.step_schema import StepInfo
from src.api.v1.workout.services import format_datetime_utc
from src.core.models.models import UserStepModel
from src.wrs.api import outcome as outcome_service


def send_step_count(requests: List[StepInfo], user: CurrentUser, db: Session):
    user_steps = []
    steps_info = []
    for step_info in requests:
        user_steps.append(
            UserStepModel(
                user_id=user.user_id,
                tenant_id=user.tenant.id,
                step_count=step_info.step_count,
                start_at=step_info.start_at,
                end_at=step_info.end_at,
            )
        )
        steps_info.append(
            {
                "startDate": format_datetime_utc(step_info.start_at),
                "endDate": format_datetime_utc(step_info.end_at),
                "stepCount": step_info.step_count,
                "stepDuration": step_info.step_duration,
            }
        )

    outcome_service.send_step_count({"userUuid": user.user_uuid or user.user_id, "stepInfo": steps_info})

    db.bulk_save_objects(user_steps)
    db.commit()
