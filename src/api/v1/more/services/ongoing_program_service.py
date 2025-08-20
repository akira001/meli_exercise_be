from datetime import datetime, timedelta, timezone
from typing import List

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.api.auth.schemas.auth_schemas import CurrentUser
from src.api.v1.more.schemas.ongoing_program_schema import OngoingProgramDetail
from src.api.v1.more.services import INFINITY
from src.core.commons.error_message_commons import USER_NOT_FOUND
from src.core.constants.protocol_constants import PROTOCOL_TYPE
from src.core.enums.enums import ProtocolStatus, TenantType
from src.core.exception.application_exceptions import NotFoundException
from src.core.models.models import UserModel, UserTreatmentModel, WorkoutModel


def get_ongoing_program(current_user: CurrentUser, db: Session) -> List[OngoingProgramDetail]:
    if not current_user.user_uuid:
        return []

    user_id = current_user.user_id
    tenant_id = current_user.tenant.id
    provided_channel = ""
    tenant = next(filter(lambda bp: bp.name == current_user.tenant.name.upper(), TenantType), None)
    if tenant:
        provided_channel = tenant.value

    user = db.execute(select(UserModel).where(UserModel.id == user_id)).scalar_one_or_none()
    if not user:
        raise NotFoundException(USER_NOT_FOUND)

    user_registered_at = user.registered_at if user.registered_at else user.created_at
    current_time = datetime.now(timezone.utc)
    current_date = current_time.date()
    results = []

    treatments = (
        db.execute(
            select(UserTreatmentModel).where(
                UserTreatmentModel.user_id == user_id,
                UserTreatmentModel.tenant_id == tenant_id,
            )
        )
        .scalars()
        .all()
    )

    tkra_protocol_name = PROTOCOL_TYPE["TKRA"]["name"]
    tkra_protocol_subname = PROTOCOL_TYPE["TKRA"]["subname"]
    tkra_protocol_treatment_id = PROTOCOL_TYPE["TKRA"]["treatment_id"]
    tkra_protocol_duration_days = PROTOCOL_TYPE["TKRA"]["duration_days"]
    tkra_protocol_recovery_part = PROTOCOL_TYPE["TKRA"]["recovery_part"]

    is_active_tkra = False

    for treatment in treatments:
        if treatment.treatment_uuid == tkra_protocol_treatment_id:
            days_since_surgery = (current_date - treatment.occurrence_date).days if treatment.occurrence_date else 0

            if not treatment.applied_at:
                break

            occurrence_date = treatment.occurrence_date if treatment.occurrence_date else None
            start_date = treatment.applied_at.date()

            protocol_end_date = occurrence_date + timedelta(days=tkra_protocol_duration_days)
            half_year_limit_date = occurrence_date + timedelta(days=180)

            if protocol_end_date <= start_date <= half_year_limit_date:
                is_active_tkra = True
                status = ProtocolStatus.IN_PROGRESS.name
                end_date = start_date + timedelta(days=1)

                if current_date >= end_date:
                    is_active_tkra = False
                    status = ProtocolStatus.COMPLETED.name

            elif protocol_end_date > start_date:
                is_active_tkra = True
                status = ProtocolStatus.IN_PROGRESS.name
                end_date = protocol_end_date

                workout_latest = db.execute(
                    select(WorkoutModel)
                    .where(
                        WorkoutModel.user_id == user_id,
                        WorkoutModel.tenant_id == tenant_id,
                    )
                    .order_by(WorkoutModel.created_at.desc())
                    .limit(1)
                ).scalar_one_or_none()
                if workout_latest:
                    days_since_workout = (current_date - workout_latest.created_at.date()).days
                    end_date = end_date + timedelta(days=days_since_workout)
            else:
                continue

            results.append(
                OngoingProgramDetail(
                    protocol_name=tkra_protocol_name,
                    protocol_subname=tkra_protocol_subname,
                    program_duration=str(tkra_protocol_duration_days),
                    days_since_surgery=str(days_since_surgery),
                    start_date=start_date.isoformat() if start_date else "",
                    end_date=end_date.isoformat() if end_date else "",
                    recovery_part=tkra_protocol_recovery_part,
                    status=status,
                    provided_channel=provided_channel,
                )
            )

    if is_active_tkra:
        default_status = ProtocolStatus.POSTPONED.name
    else:
        default_status = ProtocolStatus.IN_PROGRESS.name

    protocol_default = PROTOCOL_TYPE["DEFAULT"]
    results.insert(
        0,
        OngoingProgramDetail(
            protocol_name=protocol_default["name"],
            protocol_subname=protocol_default["subname"],
            program_duration=protocol_default["duration_days"],
            days_since_surgery=str((current_date - user_registered_at.date()).days if user_registered_at else 0),
            start_date=user_registered_at.date().isoformat() if user_registered_at else "",
            end_date=INFINITY,
            recovery_part=protocol_default["recovery_part"],
            status=default_status,
            provided_channel=provided_channel,
        ),
    )

    return results
