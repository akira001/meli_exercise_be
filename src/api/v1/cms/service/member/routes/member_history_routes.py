from fastapi import APIRouter, Depends, Path
from sqlalchemy.orm import Session
from starlette import status

from src.api.v1.cms.service.inquiry_management.schemas.inquiry_management_schema import (
    InquiryReply,
)
from src.api.v1.cms.service.member.schemas.member_history_schema import (
    ActivityFilterParams,
    MemberSummaryFilter,
)
from src.api.v1.cms.service.member.services import member_history_service
from src.core.commons.response_commons import CommonResponse, Message, PaginatedResponse
from src.core.constants.path_constants import (
    ACCESS_LOG,
    ADMIN,
    BLOOD_PRESSURE,
    BLOOD_PRESSURE_CHART,
    BLOOD_SUGAR,
    BLOOD_SUGAR_CHART,
    BMI,
    BMI_CHART,
    BODY_SCORE,
    HISTORY,
    INQUIRY,
    MEMBER_SETTING,
    RADAR_CHART,
    RECOVERY_CHART,
    STEP_RECORD_CHART,
    V1,
    WORKOUT,
    WORKOUT_TIME_CHART,
)
from src.core.constants.path_variable_constants import INQUIRY_ID, USER_ID
from src.core.database import get_db
from src.core.enums.enums import Action, Feature
from src.deps.deps import require_permission

router = APIRouter(prefix=ADMIN + V1 + MEMBER_SETTING + HISTORY, tags=["member_history"])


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


@router.get(RADAR_CHART + USER_ID, response_model=CommonResponse)
def get_member_radar_chart(
    user_id: str,
    request: MemberSummaryFilter = Depends(),
    current_user=Depends(require_permission(Feature.MEMBER_SETTING.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=member_history_service.get_member_radar_chart(user_id, request, current_user, db),
        success=True,
    )


@router.get(WORKOUT_TIME_CHART + USER_ID, response_model=CommonResponse, response_model_exclude_none=True)
def get_member_workout_time_chart(
    user_id: str,
    request: MemberSummaryFilter = Depends(),
    current_user=Depends(require_permission(Feature.MEMBER_SETTING.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=member_history_service.get_member_workout_time_chart(user_id, request, current_user, db),
        success=True,
    )


@router.get(RECOVERY_CHART + USER_ID, response_model=CommonResponse)
def get_member_recovery_chart(
    user_id: str,
    request: MemberSummaryFilter = Depends(),
    current_user=Depends(require_permission(Feature.MEMBER_SETTING.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=member_history_service.get_member_recovery_chart(user_id, request, current_user, db),
        success=True,
    )


@router.get(STEP_RECORD_CHART + USER_ID, response_model=CommonResponse)
def get_member_step_record_chart(
    user_id: str,
    request: MemberSummaryFilter = Depends(),
    current_user=Depends(require_permission(Feature.MEMBER_SETTING.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=member_history_service.get_member_step_record_chart(user_id, request, current_user, db),
        success=True,
    )


@router.get(BMI_CHART + USER_ID, response_model=CommonResponse)
def get_member_bmi_chart(
    user_id: str,
    request: MemberSummaryFilter = Depends(),
    current_user=Depends(require_permission(Feature.MEMBER_SETTING.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=member_history_service.get_member_bmi_chart(user_id, request, current_user, db),
        success=True,
    )


@router.get(BLOOD_SUGAR_CHART + USER_ID, response_model=CommonResponse)
def get_member_blood_sugar_chart(
    user_id: str,
    request: MemberSummaryFilter = Depends(),
    current_user=Depends(require_permission(Feature.MEMBER_SETTING.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=member_history_service.get_member_blood_sugar_chart(user_id, request, current_user, db),
        success=True,
    )


@router.get(BLOOD_PRESSURE_CHART + USER_ID, response_model=CommonResponse)
def get_member_blood_pressure_chart(
    user_id: str,
    request: MemberSummaryFilter = Depends(),
    current_user=Depends(require_permission(Feature.MEMBER_SETTING.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=member_history_service.get_member_blood_pressure_chart(user_id, request, current_user, db),
        success=True,
    )


@router.get(BODY_SCORE + USER_ID, response_model=CommonResponse)
def get_member_body_score(
    user_id: str,
    request: MemberSummaryFilter = Depends(),
    current_user=Depends(require_permission(Feature.MEMBER_SETTING.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=member_history_service.get_member_body_score(user_id, request, current_user, db),
        success=True,
    )


@router.get(ACCESS_LOG + USER_ID, response_model=PaginatedResponse)
def get_member_access_log(
    user_id: str,
    request: ActivityFilterParams = Depends(),
    current_user=Depends(require_permission(Feature.MEMBER_SETTING.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    return member_history_service.get_member_access_log(user_id, request, current_user, db)


@router.get(USER_ID + INQUIRY, response_model=PaginatedResponse)
def get_member_inquiry(
    user_id: str,
    request: ActivityFilterParams = Depends(),
    current_user=Depends(require_permission(Feature.INQUIRY.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    return member_history_service.get_member_inquiry(user_id, request, current_user, db)


@router.post(INQUIRY + INQUIRY_ID, response_model=CommonResponse)
def reply_member_inquiry(
    request: InquiryReply,
    inquiry_id: str = Path(alias="inquiryId"),
    current_user=Depends(require_permission(Feature.INQUIRY.name, Action.UPDATE.name)),
    db: Session = Depends(get_db),
):
    member_history_service.reply_member_inquiry(inquiry_id, request, current_user, db)
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=None,
        success=True,
    )
