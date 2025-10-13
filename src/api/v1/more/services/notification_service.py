from datetime import date, datetime, timezone
from typing import List

from sqlalchemy import select
from sqlalchemy.orm import Session

from src.api.auth.schemas.auth_schemas import CurrentUser
from src.api.v1.more.repository.notification_repository import (
    get_notification_detail,
    get_user_notification_history,
)
from src.api.v1.more.schemas.notification_schema import (
    NotificationItem,
    RepresentativeImage,
    UpdateStatusNotification,
)
from src.core.commons.error_message_commons import (
    INVALID_USER_NOTICE_STATUS,
    NOTICE_NOT_FOUND,
)
from src.core.enums.enums import NoticeType, UserNotificationStatus
from src.core.exception.application_exceptions import (
    NotFoundException,
    ValidationException,
)
from src.core.models.models import NoticeImage, UserNotificationModel
from src.core.utils.function_utils import (
    remove_all_tags,
    replace_img_src_with,
    replace_url_extension,
    trim_text,
)


def get_user_notifications(start_date: date, end_date: date, current_user: CurrentUser, db: Session) -> List[NotificationItem]:
    notifications: List[NotificationItem] = []
    user_notifications = get_user_notification_history(start_date, end_date, current_user, db)

    notice_type_workout = {e.name for e in [NoticeType.WORKOUT_STEPS, NoticeType.WORKOUT_EXERCISE]}

    for row in user_notifications:
        representative_image = None
        if row.notice_type and row.notice_type.upper() in notice_type_workout:
            posting_start_at = row.created_at
            notice_type = row.notice_type
            title = row.title
            content = row.content
            content_type = row.content_type
        else:
            posting_start_at = row.admin_posting_start_at
            notice_type = row.admin_notice_type
            title = row.admin_notice_title
            content = trim_text(remove_all_tags(row.admin_content))
            content_type = row.admin_content_type

            representative_image = get_representative_image(
                notice_type=notice_type or "",
                notice_uuid=row.notice_uuid or "",
                is_publish_representative_image=row.admin_is_publish_representative_image,
                db=db,
            )

        title = trim_text(title)
        notifications.append(
            NotificationItem(
                id=row.uuid,
                notice_type=notice_type or "",
                title=title or "",
                content_type=content_type or "",
                content=content or "",
                status=row.status_user.upper() if row.status_user else "",
                representative_image=representative_image,
                posting_start_at=posting_start_at,
                created_at=row.created_at,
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


def get_user_notification_detail(notice_id: str, current_user: CurrentUser, db: Session):
    user_noti_detail = get_notification_detail(notice_id, db)
    if not user_noti_detail:
        return None

    notice_type_workout = {e.name for e in [NoticeType.WORKOUT_STEPS, NoticeType.WORKOUT_EXERCISE]}
    representative_image = None

    notice_detail = user_noti_detail[0]
    if notice_detail.notice_type and notice_detail.notice_type.upper() in notice_type_workout:
        posting_start_at = notice_detail.created_at
        notice_type = notice_detail.notice_type
        title = notice_detail.title
        content = notice_detail.content
        content_type = notice_detail.content_type
    else:
        posting_start_at = notice_detail.admin_posting_start_at
        notice_type = notice_detail.admin_notice_type
        title = notice_detail.admin_notice_title
        content = replace_img_src_with(notice_detail.admin_content, "webp")
        content_type = notice_detail.admin_content_type

        representative_image = get_representative_image(
            notice_type=notice_type or "",
            notice_uuid=notice_detail.notice_uuid or "",
            is_publish_representative_image=notice_detail.admin_is_publish_representative_image,
            db=db,
        )

    return NotificationItem(
        id=notice_detail.uuid,
        notice_type=notice_type or "",
        title=title or "",
        content_type=content_type or "",
        content=content or "",
        status=notice_detail.status_user.upper() if notice_detail.status_user else "",
        representative_image=representative_image,
        posting_start_at=posting_start_at,
        created_at=notice_detail.created_at,
    )


def get_representative_image(notice_type: str, notice_uuid: str, is_publish_representative_image: bool, db: Session):
    representative_image = None
    if notice_type.upper() == NoticeType.EVENT.name:
        notice_image = db.execute(
            select(NoticeImage.uuid, NoticeImage.url, NoticeImage.file_name, NoticeImage.file_size).where(
                NoticeImage.notice == notice_uuid, NoticeImage.is_representative_image.is_(True)
            )
        ).first()

        if notice_image and is_publish_representative_image:
            representative_image = RepresentativeImage(
                url=replace_url_extension(notice_image.url, "webp") or "",
                size=notice_image.file_size or 0,
                name=notice_image.file_name or "",
            )
    return representative_image
