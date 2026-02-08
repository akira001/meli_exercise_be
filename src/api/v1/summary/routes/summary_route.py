from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from starlette import status

from src.api.v1.summary.schemas.summary_schema import BloodPressureItem, BloodSugarItem
from src.api.v1.summary.services import summary_service
from src.core.commons.message_commons import (
    UPDATE_BLOOD_PRESSURE_SUCCESSFULLY,
    UPDATE_BLOOD_SUGAR_SUCCESSFULLY,
)
from src.core.commons.response_commons import CommonResponse, Message
from src.core.constants.path_constants import (
    BLOOD_PRESSURE_CHART,
    BLOOD_SUGAR_CHART,
    BMI_CHART,
    BODY_SCORE,
    EXERCISE,
    RADAR_CHART,
    RECOVERY_CHART,
    STEP_RECORD_CHART,
    SUMMARY,
    UPDATE_BLOOD_PRESSURE,
    UPDATE_BLOOD_SUGAR,
    V1,
    WORKOUT_TIME_CHART,
)
from src.core.database import get_db
from src.core.enums.enums import Action, Feature
from src.deps.deps import require_permission

router = APIRouter(prefix=EXERCISE + V1 + SUMMARY, tags=["summary"])


@router.get(RADAR_CHART, response_model=CommonResponse)
def get_radar_chart(
    start_date: date = Query(None, alias="startDate"),
    end_date: date = Query(None, alias="endDate"),
    current_user=Depends(require_permission(Feature.SUMMARY.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=summary_service.get_radar_data(start_date, end_date, current_user, db, None),
        success=True,
    )


@router.get(WORKOUT_TIME_CHART, response_model=CommonResponse, response_model_exclude_none=True)
def get_workout_time_chart(
    start_date: date = Query(None, alias="startDate"),
    end_date: date = Query(None, alias="endDate"),
    current_user=Depends(require_permission(Feature.SUMMARY.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=summary_service.get_workout_time_chart(start_date, end_date, current_user, db, None),
        success=True,
    )


@router.get(RECOVERY_CHART, response_model=CommonResponse)
def get_recovery_chart(
    current_user=Depends(require_permission(Feature.SUMMARY.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=summary_service.get_recovery_chart(current_user, db, None),
        success=True,
    )


@router.get(STEP_RECORD_CHART, response_model=CommonResponse)
def get_step_record_chart(
    current_user=Depends(require_permission(Feature.SUMMARY.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=summary_service.get_step_record_chart(current_user, db, None),
        success=True,
    )


@router.get(BMI_CHART, response_model=CommonResponse)
def get_bmi_chart(
    current_user=Depends(require_permission(Feature.SUMMARY.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=summary_service.get_bmi_chart(current_user, db, None),
        success=True,
    )


@router.post(UPDATE_BLOOD_SUGAR, response_model=CommonResponse)
def update_blood_sugar(
    request: BloodSugarItem,
    current_user=Depends(require_permission(Feature.SUMMARY.name, Action.UPDATE.name)),
    db: Session = Depends(get_db),
):
    summary_service.update_blood_sugar(request, current_user, db)
    return CommonResponse(
        message=Message(description=UPDATE_BLOOD_SUGAR_SUCCESSFULLY, code=status.HTTP_200_OK),
        data=None,
        success=True,
    )


@router.get(BLOOD_SUGAR_CHART, response_model=CommonResponse)
def get_blood_sugar_chart(
    current_user=Depends(require_permission(Feature.SUMMARY.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=summary_service.get_blood_sugar_chart(current_user, db, None),
        success=True,
    )


@router.post(UPDATE_BLOOD_PRESSURE, response_model=CommonResponse)
def update_blood_pressure(
    request: BloodPressureItem,
    current_user=Depends(require_permission(Feature.SUMMARY.name, Action.UPDATE.name)),
    db: Session = Depends(get_db),
):
    summary_service.update_blood_pressure(request, current_user, db)
    return CommonResponse(
        message=Message(description=UPDATE_BLOOD_PRESSURE_SUCCESSFULLY, code=status.HTTP_200_OK),
        data=None,
        success=True,
    )


@router.get(BLOOD_PRESSURE_CHART, response_model=CommonResponse)
def get_blood_pressure_chart(
    current_user=Depends(require_permission(Feature.SUMMARY.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=summary_service.get_blood_pressure_chart(current_user, db, None),
        success=True,
    )


@router.get(BODY_SCORE, response_model=CommonResponse)
def get_body_score(
    current_user=Depends(require_permission(Feature.SUMMARY.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=summary_service.get_body_score(current_user, db, None),
        success=True,
    )
