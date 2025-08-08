from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from src.api.v1.cms.service.member.schemas.member_history_schema import (
    ActivityFilterParams,
)
from src.api.v1.cms.service.member.services import member_history_service
from src.core.commons.response_commons import PaginatedResponse
from src.core.constants.path_constants import (
    ADMIN,
    BLOOD_PRESSURE,
    BLOOD_SUGAR,
    BMI,
    HISTORY,
    MEMBER_SETTING,
    V1,
    WORKOUT,
)
from src.core.constants.path_variable_constants import USER_ID
from src.core.database import get_db
from src.core.enums.enums import Action, Feature
from src.deps.deps import require_permission

router = APIRouter(prefix=ADMIN + V1 + MEMBER_SETTING + HISTORY, tags=["member_setting"])


@router.get(WORKOUT + USER_ID, response_model=PaginatedResponse)
def get_member_workout_history(
    user_id: str,
    request: ActivityFilterParams = Depends(),
    current_user=Depends(require_permission(Feature.MEMBER_SETTING.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    return member_history_service.get_member_workout_history(user_id, request, current_user, db)


@router.get(BMI + USER_ID, response_model=PaginatedResponse)
def get_bmi_history(
    user_id: str,
    request: ActivityFilterParams = Depends(),
    current_user=Depends(require_permission(Feature.MEMBER_SETTING.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    return member_history_service.get_bmi_history(user_id, request, current_user, db)


@router.get(BLOOD_SUGAR + USER_ID, response_model=PaginatedResponse)
def get_blood_sugar_history(
    user_id: str,
    request: ActivityFilterParams = Depends(),
    current_user=Depends(require_permission(Feature.MEMBER_SETTING.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    return member_history_service.get_blood_sugar_history(user_id, request, current_user, db)


@router.get(BLOOD_PRESSURE + USER_ID, response_model=PaginatedResponse)
def get_blood_pressure_history(
    user_id: str,
    request: ActivityFilterParams = Depends(),
    current_user=Depends(require_permission(Feature.MEMBER_SETTING.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    return member_history_service.get_blood_pressure_history(user_id, request, current_user, db)
