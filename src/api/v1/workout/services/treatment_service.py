from typing import List

from sqlalchemy.orm import Session

from src.api.auth.schemas.auth_schemas import CurrentUser
from src.api.v1.workout.schemas.treatment_schema import Treatment
from src.wrs.api import treatment as external_service


def get_treatment(current_user: CurrentUser, db: Session) -> List[Treatment]:
    return external_service.get_treatment()
