from datetime import date, datetime, timedelta, timezone
from typing import List

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.api.auth.schemas.auth_schemas import CurrentUser
from src.api.v1.more.schemas.notification_schema import (
    NotificationItem,
    UpdateStatusNotification,
)
from src.core.commons.error_message_commons import (
    INVALID_USER_NOTICE_STATUS,
    NOTICE_NOT_FOUND,
)
from src.core.enums.enums import NoticeDisplayStatus, UserNotificationStatus
from src.core.exception.application_exceptions import (
    NotFoundException,
    ValidationException,
)
from src.core.models.models import NoticeModel, UserNotificationModel


def get_user_notifications(start_date: date, end_date: date, current_user: CurrentUser, db: Session) -> List[NotificationItem]:
    notifications: List[NotificationItem] = []
    query = (
        select(UserNotificationModel, NoticeModel)
        .join(NoticeModel, UserNotificationModel.notice_uuid == NoticeModel.uuid)
        .where(
            NoticeModel.status == NoticeDisplayStatus.DISPLAY,
            UserNotificationModel.user_id == current_user.user_id,
            UserNotificationModel.tenant_id == current_user.tenant.id,
            UserNotificationModel.created_at >= start_date,
            UserNotificationModel.created_at <= end_date + timedelta(days=1),
        )
        .order_by(UserNotificationModel.created_at.desc())
    )
    user_notifications = db.execute(query).all()

    for user_noti, admin_notice in user_notifications:
        notifications.append(
            NotificationItem(
                id=user_noti.uuid,
                notice_type=user_noti.notice_type.upper() if user_noti.notice_type else "",
                title=user_noti.title or "",
                content_type=user_noti.content_type.upper() if user_noti.content_type else "",
                content=user_noti.content or "",
                status=user_noti.status_user.upper() if user_noti.status_user else "",
                posting_start_at=admin_notice.posting_start_at or None,
                created_at=user_noti.created_at,
            )
        )

    return notifications


def update_status_user_notification(notice_id: str, request: UpdateStatusNotification, current_user: CurrentUser, db: Session):
    if request.status:
        valid_status = {e.name for e in UserNotificationStatus}
        if request.status.upper() not in valid_status:
            raise ValidationException(message=INVALID_USER_NOTICE_STATUS)

    user_notification_model = db.execute(
        select(UserNotificationModel).where(UserNotificationModel.uuid == notice_id)
    ).scalar_one_or_none()

    if not user_notification_model:
        raise NotFoundException(NOTICE_NOT_FOUND)

    user_notification_model.status_user = request.status.upper()
    user_notification_model.updated_at = datetime.now(timezone.utc)
    user_notification_model.updated_by = current_user.user_id
    db.commit()
