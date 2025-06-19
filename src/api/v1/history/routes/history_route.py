from datetime import date
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from starlette import status

from src.api.v1.history.services import history_service
from src.core.commons.response_commons import CommonResponse, Message
from src.core.constants.path_constants import EXERCISE, HISTORY, V1
from src.core.database import get_db
from src.core.enums.enums import Action, Feature
from src.deps.deps import require_permission

router = APIRouter(prefix=EXERCISE + V1 + HISTORY, tags=["history"])


@router.get("", response_model=CommonResponse)
def get_history_workout(
    start_date: date = Query(None, alias="startDate"),
    end_date: Optional[date] = Query(None, alias="endDate"),
    current_user=Depends(require_permission(Feature.WORKOUT.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=history_service.get_history_workout(start_date, end_date, current_user, db),
        success=True,
    )
