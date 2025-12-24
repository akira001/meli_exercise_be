from datetime import date
from typing import List

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from starlette import status

from src.api.v1.step.schemas.step_schema import StepInfo, StepInfoDaily
from src.api.v1.step.services import step_service
from src.core.commons.message_commons import (
    SEND_STEP_COUNT_SUCCESSFULLY,
    SEND_STEP_DAILY_SUCCESSFULLY,
)
from src.core.commons.response_commons import CommonResponse, Message
from src.core.constants.path_constants import DAILY, EXERCISE, MESSAGE, STEP, V1
from src.core.database import get_db
from src.core.enums.enums import Action, Feature
from src.deps.deps import require_permission

router = APIRouter(prefix=EXERCISE + V1 + STEP, tags=["step"])


@router.post("", response_model=CommonResponse)
def send_step_count(
    requests: List[StepInfo],
    current_user=Depends(require_permission(Feature.STEP.name, Action.CREATE.name)),
    db: Session = Depends(get_db),
):
    step_service.send_step_count(requests, current_user, db),
    return CommonResponse(
        message=Message(description=SEND_STEP_COUNT_SUCCESSFULLY, code=status.HTTP_200_OK), data=None, success=True
    )


@router.get(DAILY, response_model=CommonResponse)
def get_step_daily(
    start_date: date = Query(alias="startDate"),
    current_user=Depends(require_permission(Feature.STEP.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=step_service.get_step_daily(start_date, current_user, db),
        success=True,
    )


@router.post(DAILY, response_model=CommonResponse)
def send_step_daily(
    requests: StepInfoDaily,
    current_user=Depends(require_permission(Feature.STEP.name, Action.CREATE.name)),
    db: Session = Depends(get_db),
):
    step_service.send_step_count_daily(requests, current_user, db),
    return CommonResponse(
        message=Message(description=SEND_STEP_DAILY_SUCCESSFULLY, code=status.HTTP_200_OK), data=None, success=True
    )


@router.get(MESSAGE, response_model=CommonResponse)
def get_step_message(
    start_date: date = Query(alias="startDate"),
    current_user=Depends(require_permission(Feature.STEP.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=step_service.get_step_message(start_date, current_user, db),
        success=True,
    )
