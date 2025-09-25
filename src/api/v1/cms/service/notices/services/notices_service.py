import uuid as uuid_pkg
from datetime import datetime, timezone

from sqlalchemy import delete, func, select
from sqlalchemy.orm import Session
from starlette import status

from src.api.auth.schemas.auth_schemas import CurrentUser
from src.api.v1.cms.service.notices.schemas.notices_schema import (
    CreateNotice,
    NoticeData,
    NoticeFilterParams,
    NoticeItem,
    UpdateNotice,
    UpdateStatusNotice,
)
from src.core.commons.error_message_commons import (
    INVALID_CONTENT_TYPE,
    INVALID_NOTICE_STATUS,
    INVALID_NOTICE_TYPE,
    NOTICE_NOT_FOUND,
    START_TIME_BEFORE_END_TIME,
)
from src.core.commons.response_commons import Message, PaginatedAnyResponse
from src.core.enums.enums import (
    ContentType,
    NoticeDisplayStatus,
    NoticeSearchType,
    NoticeType,
)
from src.core.exception.application_exceptions import (
    NotFoundException,
    ValidationException,
)
from src.core.models.models import NoticeModel, UserModel, UserNotificationModel
from src.scheduler import tasks
from src.scheduler.config_scheduler import scheduler


def get_notices(request: NoticeFilterParams, current_user: CurrentUser, db: Session) -> PaginatedAnyResponse:
    page = request.page
    size = request.size
    skip = (page - 1) * size

    query = db.query(NoticeModel).order_by(NoticeModel.created_at.desc())

    if request.from_date and request.to_date:
        query = query.where(func.date(NoticeModel.created_at).between(request.from_date, request.to_date))

    if request.status:
        status_list = [st.strip().upper() for st in request.status.split(",") if st.strip()]
        valid_status = {e.name for e in NoticeDisplayStatus}
        if not set(status_list).issubset(valid_status):
            raise ValidationException(message=INVALID_NOTICE_STATUS)
        query = query.where(NoticeModel.status.in_(status_list))

    if request.search_type and request.search_value:
        query = _apply_notice_search_filters(request, query)

    notice_list_pagination = query.offset(skip).limit(size).all()
    total = query.count()
    pic_maps = get_notice_pic(notice_list_pagination, db)

    notices_final = []
    for notice in notice_list_pagination:
        pic_name = pic_maps.get(notice.created_by) if notice.created_by else ""
        notices_final.append(
            NoticeItem(
                id=notice.uuid,
                notice_type=notice.type.upper() if notice.type else "",
                posting_start_at=notice.posting_start_at or None,
                posting_end_at=notice.posting_end_at or None,
                title=notice.title or "",
                content=notice.content or "",
                content_type=notice.content_type.upper() if notice.content_type else "",
                pic=pic_name,
                is_pushed=notice.is_pushed,
                is_displayed=notice.is_displayed,
                is_published=False,
                status=notice.status.upper(),
                created_at=notice.created_at,
            )
        )

    result = NoticeData(
        count_pending=sum(item.status == NoticeDisplayStatus.PENDING.value for item in notices_final),
        count_display=sum(item.status == NoticeDisplayStatus.DISPLAY.value for item in notices_final),
        count_not_display=sum(item.status == NoticeDisplayStatus.NOT_DISPLAY.value for item in notices_final),
        notices=notices_final,
    )

    return PaginatedAnyResponse(
        message=Message(code=status.HTTP_200_OK),
        page=page,
        size=size,
        total=total,
        data=result,
    )


def create_notices(request: CreateNotice, current_user: CurrentUser, db: Session):
    validate_notice_parameter(
        request.posting_start_at, request.posting_end_at, request.notice_type, request.content_type, request.status
    )

    uuid = str(uuid_pkg.uuid4())
    current_time = datetime.now(timezone.utc)
    notice = NoticeModel(
        uuid=uuid,
        type=request.notice_type.upper(),
        title=request.title,
        content=request.content,
        content_type=request.content_type.upper(),
        posting_start_at=request.posting_start_at,
        posting_end_at=request.posting_end_at,
        status=request.status.upper(),
        is_displayed=request.is_displayed,
        is_pushed=request.is_pushed,
        created_by=current_user.user_id,
        created_at=current_time,
        updated_at=current_time,
    )
    db.add(notice)

    db.commit()

    if request.posting_start_at and notice.is_pushed:
        scheduler.update_job_schedule(uuid, request.posting_start_at, [notice])


def _apply_notice_search_filters(request: NoticeFilterParams, query):
    if request.search_type == NoticeSearchType.TITLE:
        return query.where(NoticeModel.title.like(f"%{request.search_value}%"))
    elif request.search_type == NoticeSearchType.TITLE_CONTENT:
        return query.where(
            NoticeModel.title.like(f"%{request.search_value}%") | NoticeModel.content.like(f"%{request.search_value}%")
        )
    elif request.search_type == NoticeSearchType.PIC:
        query = query.join(UserModel, NoticeModel.created_by == UserModel.id)
        return query.where(UserModel.user_name.like(f"%{request.search_value}%"))
    return query


def get_notice_pic(notice_list, db: Session) -> dict:
    pic_ids = list(set([item.created_by for item in notice_list if item.created_by]))
    pics = db.execute(select(UserModel).where(UserModel.id.in_(pic_ids))).scalars().all()
    pic_maps = {pic.id: pic.user_name for pic in pics}
    return pic_maps


def update_notice(notice_id: str, request: UpdateNotice, current_user: CurrentUser, db: Session):
    validate_notice_parameter(
        request.posting_start_at, request.posting_end_at, request.notice_type, request.content_type, request.status
    )

    notice_model = db.execute(select(NoticeModel).where(NoticeModel.uuid == notice_id)).scalar_one_or_none()

    if not notice_model:
        raise NotFoundException(NOTICE_NOT_FOUND)

    old_posting_start_at = notice_model.posting_start_at

    current_time = datetime.now(timezone.utc)
    notice_model.notice_type = request.notice_type.upper()
    notice_model.posting_start_at = request.posting_start_at
    notice_model.posting_end_at = request.posting_end_at
    notice_model.is_pushed = request.is_pushed
    notice_model.status = request.status.upper()
    notice_model.title = request.title
    notice_model.content = request.content
    notice_model.content_type = request.content_type.upper()
    notice_model.is_displayed = request.is_displayed
    notice_model.updated_at = current_time
    notice_model.updated_by = current_user.user_id

    if request.is_resend_now:
        tasks.send_job_now(notice_model, db)
    elif old_posting_start_at != request.posting_start_at and request.posting_start_at and notice_model.is_pushed:
        db.execute(delete(UserNotificationModel).where(UserNotificationModel.notice_uuid == notice_id))
        scheduler.update_job_schedule(notice_id, request.posting_start_at, [notice_model])
    db.commit()


def validate_notice_parameter(
    start_at: datetime | None,
    end_at: datetime | None,
    notice_type: str | None,
    content_type: str | None,
    notice_status: str | None,
):
    if start_at and end_at and start_at > end_at:
        raise ValidationException(message=START_TIME_BEFORE_END_TIME)

    if notice_type:
        valid_types = {e.name for e in NoticeType}
        if notice_type.upper() not in valid_types:
            raise ValidationException(message=INVALID_NOTICE_TYPE)

    if content_type:
        valid_contents = {e.name for e in ContentType}
        if content_type.upper() not in valid_contents:
            raise ValidationException(message=INVALID_CONTENT_TYPE)

    if notice_status:
        valid_status = {e.name for e in NoticeDisplayStatus}
        if notice_status.upper() not in valid_status:
            raise ValidationException(message=INVALID_NOTICE_STATUS)


def update_status(notice_id: str, request: UpdateStatusNotice, current_user: CurrentUser, db: Session):
    if request.status:
        valid_status = {e.name for e in [NoticeDisplayStatus.DISPLAY, NoticeDisplayStatus.NOT_DISPLAY]}
        if request.status.upper() not in valid_status:
            raise ValidationException(message=INVALID_NOTICE_STATUS)

    notice_model = db.execute(select(NoticeModel).where(NoticeModel.uuid == notice_id)).scalar_one_or_none()

    if not notice_model:
        raise NotFoundException(NOTICE_NOT_FOUND)

    notice_model.status = request.status.upper()
    notice_model.is_displayed = request.status.upper() == NoticeDisplayStatus.DISPLAY.name
    notice_model.updated_at = datetime.now(timezone.utc)
    notice_model.updated_by = current_user.user_id
    db.commit()


# def upload_images(files: List[UploadFile]):
#
#     if len(files) > settings.MAX_ATTACHMENTS:
#         raise ValidationException(
#             message=TOO_MANY_FILE.format(MAX_ATTACHMENTS=settings.MAX_ATTACHMENTS), error_code=ErrorCode.VALIDATION_FAILED
#         )
#
#     uploaded_urls = []
#
#     for file in files:
#         content = await file.read()
#         # validate_file(file, content)
#         # url = upload_to_s3(file, content)
#         # uploaded_urls.append(url)
#     return {"message": "Notice created successfully", "image_urls": uploaded_urls}
