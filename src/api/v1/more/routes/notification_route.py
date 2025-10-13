from datetime import date

from fastapi import APIRouter, Depends, Path, Query
from sqlalchemy.orm import Session
from starlette import status

from src.api.v1.more.schemas.notification_schema import UpdateStatusNotification
from src.api.v1.more.services import notification_service
from src.core.commons.response_commons import CommonResponse, Message
from src.core.constants.path_constants import EXERCISE, MORE, NOTICES, V1
from src.core.constants.path_variable_constants import NOTICE_ID
from src.core.database import get_db
from src.core.enums.enums import Action, Feature
from src.deps.deps import require_permission

router = APIRouter(prefix=EXERCISE + V1 + MORE + NOTICES, tags=["more"])


@router.get("", response_model=CommonResponse)
def get_user_notifications(
    start_date: date = Query(alias="startDate"),
    end_date: date = Query(alias="endDate"),
    current_user=Depends(require_permission(Feature.NOTIFICATION.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=notification_service.get_user_notifications(start_date, end_date, current_user, db),
        success=True,
    )


@router.put(NOTICE_ID, response_model=CommonResponse)
def update_status_user_notification(
    request: UpdateStatusNotification,
    notice_id: str = Path(alias="noticeId"),
    current_user=Depends(require_permission(Feature.NOTIFICATION.name, Action.UPDATE.name)),
    db: Session = Depends(get_db),
):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=notification_service.update_status_user_notification(notice_id, request, current_user, db),
        success=True,
    )


@router.get(NOTICE_ID, response_model=CommonResponse)
def get_user_notification_detail(
    notice_id: str = Path(alias="noticeId"),
    current_user=Depends(require_permission(Feature.NOTIFICATION.name, Action.READ.name)),
    db: Session = Depends(get_db),
):
    return CommonResponse(
        message=Message(code=status.HTTP_200_OK),
        data=notification_service.get_user_notification_detail(notice_id, current_user, db),
        success=True,
    )
