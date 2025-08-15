from datetime import datetime, timedelta, timezone
from typing import List

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.api.auth.schemas.auth_schemas import CurrentUser
from src.api.v1.more.schemas.ongoing_program_schema import OngoingProgramDetail
from src.api.v1.more.services import INFINITY
from src.core.commons.error_message_commons import USER_NOT_FOUND
from src.core.constants.protocol_constants import PROTOCOL_TYPE
from src.core.enums.enums import ProtocolStatus
from src.core.exception.application_exceptions import NotFoundException
from src.core.models.models import UserModel, UserTreatmentModel


def get_ongoing_program(current_user: CurrentUser, db: Session) -> List[OngoingProgramDetail]:
    if not current_user.user_uuid:
        return []

    user_id = current_user.user_id
    tenant_id = current_user.tenant.id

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

            start_date = treatment.applied_at if treatment.applied_at else ""
            end_date = start_date + timedelta(days=tkra_protocol_duration_days) if start_date else ""

            days_since_applied = (current_date - start_date.date()).days if start_date else 0

            if 0 <= days_since_applied <= tkra_protocol_duration_days:
                is_active_tkra = True
                results.append(
                    OngoingProgramDetail(
                        protocol_name=tkra_protocol_name,
                        protocol_subname=tkra_protocol_subname,
                        program_duration=str(tkra_protocol_duration_days),
                        days_since_surgery=str(days_since_surgery),
                        start_date=start_date.date().isoformat() if start_date else "",
                        end_date=end_date.date().isoformat() if start_date else "",
                        recovery_part=tkra_protocol_recovery_part,
                        status=ProtocolStatus.IN_PROGRESS.name,
                        provided_channel=current_user.tenant.name,
                    )
                )
            else:
                results.append(
                    OngoingProgramDetail(
                        protocol_name=treatment.treatment_name,
                        protocol_subname=tkra_protocol_subname,
                        program_duration=str(tkra_protocol_duration_days),
                        days_since_surgery=str(days_since_surgery),
                        start_date=start_date.date().isoformat() if start_date else "",
                        end_date=end_date.date().isoformat() if start_date else "",
                        recovery_part=tkra_protocol_recovery_part,
                        status=ProtocolStatus.COMPLETED,
                        provided_channel=current_user.tenant.name,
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
            provided_channel=current_user.tenant.name,
        ),
    )

    return results
